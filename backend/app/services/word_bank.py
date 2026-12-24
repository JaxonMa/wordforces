# AI 辅助生成，见根目录 README.md
"""加载四个词库与 ratings.json，并提供按分数区间抽词。"""

import json
import random
import re
from functools import lru_cache

from ..config import DATA_DIR
from ..core.vocab_estimator import VocabEstimator

BOOKS = ("cet4", "cet6", "ielts", "toefl")


def _meanings(text: str) -> set[str]:
    return {part for part in re.split(r"[,，;；、]", "".join(text.split())) if part}


def _merge_translations(target: list, items: list) -> None:
    """合并各词库的释义，丢弃同词性下没有新义项的重复条目。"""
    for item in items:
        cleaned = {name: value.strip() for name, value in item.items()}
        seen = set().union(
            *(_meanings(t["translation"]) for t in target if t.get("type") == cleaned.get("type"))
        )
        if not _meanings(cleaned["translation"]) <= seen:
            target.append(cleaned)


def _merge(target: list, items: list, key: str) -> None:
    seen = {item[key] for item in target}
    for item in items:
        cleaned = {name: value.strip() for name, value in item.items()}
        if cleaned[key] not in seen:
            seen.add(cleaned[key])
            target.append(cleaned)


class WordBank:
    def __init__(self, data_dir=DATA_DIR):
        ratings = json.loads((data_dir / "ratings.json").read_text(encoding="utf-8"))
        self.words: dict[str, dict] = {}
        for book in BOOKS:
            with (data_dir / "raw" / f"{book}.jsonl").open(encoding="utf-8") as file:
                for line in file:
                    if line.strip():
                        self._add(book, json.loads(line), ratings)
        self.pools: dict[str, list[dict]] = {
            "all": list(self.words.values()),
            **{book: [w for w in self.words.values() if book in w["books"]] for book in BOOKS},
        }
        self.estimator = VocabEstimator(word["rating"] for word in self.words.values())

    def _add(self, book: str, raw: dict, ratings: dict) -> None:
        key = raw["word"].strip().lower()
        if key not in ratings:
            return
        entry = self.words.setdefault(
            key,
            {
                "word": key,
                "rating": ratings[key],
                "books": [],
                "us_phonetic": None,
                "uk_phonetic": None,
                "translations": [],
                "phrases": [],
                "sentences": [],
            },
        )
        if book not in entry["books"]:
            entry["books"].append(book)
        entry["us_phonetic"] = entry["us_phonetic"] or raw.get("us") or None
        entry["uk_phonetic"] = entry["uk_phonetic"] or raw.get("uk") or None
        _merge_translations(entry["translations"], raw.get("translations", []))
        _merge(entry["phrases"], raw.get("phrases", []), "phrase")
        _merge(entry["sentences"], raw.get("sentences", []), "sentence")

    def get(self, word: str) -> dict | None:
        return self.words.get(word.strip().lower())

    def pick(self, low: float, high: float, book: str = "all", exclude=(), count: int = 1) -> list[dict]:
        """在 [low, high] 内随机抽词；数量不足时按与区间中点的距离补齐。"""
        excluded = set(exclude)
        available = [w for w in self.pools[book] if w["word"] not in excluded]
        inside = [w for w in available if low <= w["rating"] <= high]
        if len(inside) >= count:
            return random.sample(inside, count)
        middle = (low + high) / 2
        outside = [w for w in available if not low <= w["rating"] <= high]
        outside.sort(key=lambda w: (abs(w["rating"] - middle), random.random()))
        random.shuffle(inside)
        return inside + outside[: count - len(inside)]


@lru_cache
def get_word_bank() -> WordBank:
    return WordBank()
