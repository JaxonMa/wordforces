"""Compute Codeforces-style word ratings from wordfreq-en-25000.

Design notes: docs/word-rating.md in the wordforces repository.

    python data/rating.py

Inputs (data/raw/):
    wordfreq.json            [[word, ln(frequency)], ...]  (25,000 entries)
    cet4.jsonl, cet6.jsonl, ielts.jsonl, toefl.jsonl

Output:
    data/ratings.json        {"word": rating, ...} for every single word
                             that occurs in at least one of the four books

Requires: lemminflect, wordfreq  (pip install -r requirements.txt)
"""

from __future__ import annotations

import json
import math
from bisect import bisect_left, bisect_right
from collections import defaultdict
from pathlib import Path

import lemminflect
from wordfreq import zipf_frequency

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
OUTPUT = HERE / "ratings.json"

BOOK_FILES = ("cet4", "cet6", "ielts", "toefl")

# Order was chosen from the data: among words whose easiest book is X, the
# median wordfreq rank is 4293 (cet4), 11509 (cet6), 13736 (toefl),
# 14945 (ielts).  See docs/word-rating.md, section 4.
BOOK_TIER = {"cet4": 1, "cet6": 2, "toefl": 3, "ielts": 4}

FREQ_FLOOR = 800   # rating of the most frequent word
FREQ_SPAN = 2200   # 800 + 2200 -> 3000 at the rarest word in the list
FREQ_MAX = 3000    # rating at the top-25k boundary
STEP = 100

# For OOV words that the full wordfreq library still knows: their calibrated
# log frequency can fall below the 25k cutoff.  That tail uses 3000..3500:
# one extra order of magnitude below the cutoff spends the whole 500 points.
OOV_TAIL_SPAN = 500
OOV_TAIL_LOG10 = 1.0
EXTENDED_MAX = 3500

# A word that even full wordfreq does not know: map to this quantile of the
# in-scale (<= 3000) frequency-resolved ratings of its easiest book tier.
OOV_TIER_QUANTILE = 0.90


def snap(value: float) -> int:
    """Round to the nearest 100; .5 goes up (Python's round() is half-even)."""
    return int(math.floor(value / STEP + 0.5)) * STEP


def load_wordfreq(path: Path = RAW / "wordfreq.json") -> dict[str, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(word): float(logfreq) for word, logfreq in data}


def load_books(raw: Path = RAW) -> dict[str, set[str]]:
    books: dict[str, set[str]] = {}
    for name in BOOK_FILES:
        words: set[str] = set()
        with (raw / f"{name}.jsonl").open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    word = json.loads(line)["word"].strip().lower()
                    if word:
                        words.add(word)
        books[name] = words
    return books


def book_tier(word: str, books: dict[str, set[str]]) -> int | None:
    """Tier of the easiest book that contains the word (None if absent)."""
    tiers = [BOOK_TIER[name] for name in BOOK_FILES if word in books[name]]
    return min(tiers) if tiers else None


def lemma_set(word: str) -> set[str]:
    """All possible lemmas of a word, plus the word itself.

    ``lemminflect`` returns e.g. for "amazing":
        {"ADJ": ("amazing",), "VERB": ("amaze",)}
    so the word can belong to the "amazing" family and the "amaze" family.
    """
    lemmas = {word}
    for forms in lemminflect.getAllLemmas(word).values():
        lemmas.update(forms)
    return lemmas


def lemma_groups(wordfreq: dict[str, float]) -> dict[str, set[str]]:
    """lemma -> set of wordfreq entries that have that lemma."""
    groups: dict[str, set[str]] = defaultdict(set)
    for word in wordfreq:
        for lemma in lemma_set(word):
            groups[lemma].add(word)
    return groups


def effective_logfreqs(
    wordfreq: dict[str, float],
    words: set[str],
    groups: dict[str, set[str]],
) -> dict[str, float]:
    """Most common wordfreq form in each book word's word family.

    A book entry is a lemma ("amaze"), while wordfreq counts surface forms
    ("amazing" is far more common than "amaze").  For each book word we look
    at every wordfreq entry sharing any of its lemmas and take the MAXIMUM
    log frequency.  Thus "amaze" is rated like "amazing", not like a hapax.
    Taking max (instead of summing forms) is the conservative choice and
    leaves the calibration of unaffected words untouched.
    """
    result: dict[str, float] = {}
    for word in words:
        members: set[str] = set()
        for lemma in lemma_set(word):
            members.update(groups.get(lemma, ()))
        if members:
            result[word] = max(wordfreq[member] for member in members)
    return result


def rarity_percentile(value: float, sorted_values: list[float]) -> float:
    """Share of list entries that are more frequent than ``value``.

    Ties share the average rank (midrank): 1 - (#< + #<=) / (2N).
    """
    n = len(sorted_values)
    lo = bisect_left(sorted_values, value)   # number with value < this
    hi = bisect_right(sorted_values, value)  # number with value <= this
    return (n - hi + (hi - lo) / 2) / n


def rating_from_logfreq(value: float, sorted_values: list[float]) -> int:
    """800 + 2200 * rarity percentile, rounded to the nearest 100."""
    return min(
        FREQ_MAX,
        snap(FREQ_FLOOR + FREQ_SPAN * rarity_percentile(value, sorted_values)),
    )


def _quantile(sorted_values: list[int], q: float) -> int:
    """Nearest-rank quantile of an already sorted list (q in [0, 1])."""
    return sorted_values[int(q * (len(sorted_values) - 1))]


def fit_zipf_calibration(wordfreq: dict[str, float]) -> tuple[float, float]:
    """Least-squares fit x ≈ alpha + beta * zipf_frequency(word, 'en').

    wordfreq 3.x and the 25k snapshot are different releases, so their
    absolute zipf values differ slightly.  We map the library's scale back
    onto the snapshot's ln-frequency scale before using it for OOV words.
    """
    pairs: list[tuple[float, float]] = []
    for word, logfreq in wordfreq.items():
        z = zipf_frequency(word, "en")
        if z > 0:
            pairs.append((z, logfreq))

    n = len(pairs)
    mean_z = sum(z for z, _ in pairs) / n
    mean_x = sum(x for _, x in pairs) / n
    var_z = sum((z - mean_z) ** 2 for z, _ in pairs)
    cov = sum((z - mean_z) * (x - mean_x) for z, x in pairs)
    beta = cov / var_z
    alpha = mean_x - beta * mean_z
    return alpha, beta


def wordfreq_oov_rating(
    word: str,
    alpha: float,
    beta: float,
    min_logfreq: float,
    sorted_logfreqs: list[float],
) -> int | None:
    """Rate a word that the 25k snapshot does not contain using wordfreq.

    Returns None when even the full wordfreq library does not know the word.
    If the calibrated log frequency is still inside the snapshot's range,
    use the normal percentile formula.  If it is BELOW the 25k cutoff, use
    the 3000..3500 extension: one extra order of magnitude below the cutoff
    adds the full 500 points (k=1000).
    """
    z = zipf_frequency(word, "en")
    if z <= 0:
        return None

    logfreq = alpha + beta * z
    if logfreq >= min_logfreq:
        return rating_from_logfreq(logfreq, sorted_logfreqs)

    below = min_logfreq - logfreq
    tail = FREQ_MAX + OOV_TAIL_SPAN * min(
        1.0, below / (OOV_TAIL_LOG10 * math.log(10))
    )
    return min(EXTENDED_MAX, snap(tail))


def build_ratings(raw: Path = RAW) -> tuple[dict[str, int], dict[str, int]]:
    """Return (ratings, counts) for the union of the four word books."""
    wordfreq = load_wordfreq(raw / "wordfreq.json")
    books = load_books(raw)
    union: set[str] = set().union(*books.values())
    single_words = {word for word in union if " " not in word}

    sorted_logfreqs = sorted(wordfreq.values())
    min_logfreq = sorted_logfreqs[0]
    groups = lemma_groups(wordfreq)
    effective = effective_logfreqs(wordfreq, single_words, groups)

    ratings = {
        word: rating_from_logfreq(logfreq, sorted_logfreqs)
        for word, logfreq in effective.items()
    }

    # OOV words: the 25k snapshot has no form of them at all.  The full
    # wordfreq library may still know them (including hyphenated forms).
    alpha, beta = fit_zipf_calibration(wordfreq)
    oov_in_scale = 0
    oov_tail = 0
    for word in single_words:
        if word in ratings:
            continue
        rating = wordfreq_oov_rating(
            word, alpha, beta, min_logfreq, sorted_logfreqs
        )
        if rating is None:
            continue
        ratings[word] = rating
        if rating > FREQ_MAX:
            oov_tail += 1
        else:
            oov_in_scale += 1

    # A word that even full wordfreq does not know: we only have the book
    # tier.  Use the 90th percentile of the frequency-resolved in-scale
    # words of the same tier.
    by_tier: dict[int, list[int]] = defaultdict(list)
    for word, rating in ratings.items():
        if rating > FREQ_MAX:
            continue
        tier = book_tier(word, books)
        assert tier is not None
        by_tier[tier].append(rating)

    tier_fallback = {
        tier: _quantile(sorted(values), OOV_TIER_QUANTILE)
        for tier, values in by_tier.items()
    }

    tier_fallback_count = 0
    for word in single_words:
        if word in ratings:
            continue
        tier = book_tier(word, books)
        assert tier is not None
        ratings[word] = tier_fallback[tier]
        tier_fallback_count += 1

    counts = {
        "direct": sum(1 for word in single_words if word in wordfreq),
        "via_lemma": sum(
            1
            for word in single_words
            if word not in wordfreq and word in effective
        ),
        "oov_in_scale": oov_in_scale,
        "oov_tail": oov_tail,
        "tier_fallback": tier_fallback_count,
        "phrases": len(union) - len(single_words),
    }
    return ratings, counts


def main() -> None:
    ratings, counts = build_ratings()
    OUTPUT.write_text(
        json.dumps(ratings, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT} ({len(ratings)} words)")
    print(
        "direct wordfreq: {direct}, via lemma family: {via_lemma}, "
        "OOV via wordfreq in scale: {oov_in_scale}, "
        "OOV extended tail: {oov_tail}, "
        "tier fallback: {tier_fallback}, "
        "multi-word phrases skipped: {phrases}".format(**counts)
    )


if __name__ == "__main__":
    main()
