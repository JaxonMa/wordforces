# AI 辅助生成，见根目录 README.md
"""选择题生成与 Rating 结算。"""

import json
import random
import string

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core import rating_engine
from ..models.orm import AnswerLog, User
from .word_bank import get_word_bank

OPTION_IDS = "ABCD"
RECENT_WINDOW = 20


def meaning(entry: dict) -> str:
    return "；".join(
        f"{t['type']}. {t['translation']}" if t.get("type") else t["translation"] for t in entry["translations"][:2]
    )


def build_options(entry: dict) -> tuple[list[dict], str]:
    """返回四个释义选项与正确项 ID。干扰项取自难度相近且释义不重合的单词。"""
    own = {t["translation"] for t in entry["translations"]}
    candidates = get_word_bank().pick(
        entry["rating"] - 200, entry["rating"] + 200, exclude=[entry["word"]], count=20
    )
    texts = [meaning(entry)]
    for other in candidates:
        if len(texts) == len(OPTION_IDS):
            break
        text = meaning(other)
        if text not in texts and own.isdisjoint(t["translation"] for t in other["translations"]):
            texts.append(text)
    random.shuffle(texts)
    options = [{"option_id": key, "translation": text} for key, text in zip(OPTION_IDS, texts)]
    correct = next(o["option_id"] for o in options if o["translation"] == meaning(entry))
    return options, correct


def recent_words(db: Session, user: User) -> list[str]:
    return list(
        db.scalars(
            select(AnswerLog.word)
            .where(AnswerLog.user_id == user.id, AnswerLog.word.is_not(None))
            .order_by(AnswerLog.id.desc())
            .limit(RECENT_WINDOW)
        )
    )


def pick_ranked_word(db: Session, user: User, book: str) -> dict:
    center = min(3400, max(900, user.rating))
    return get_word_bank().pick(center - 250, center + 250, book, exclude=recent_words(db, user))[0]


def pick_championship_word(db: Session, user: User) -> dict:
    low = max(1700, min(user.rating, 3200) - 250)
    high = min(3500, user.rating + 300)
    recent = recent_words(db, user)
    spellable = set(string.ascii_lowercase + "-'")
    unspellable = [w["word"] for w in get_word_bank().pools["cet6"] if not set(w["word"]) <= spellable]
    return get_word_bank().pick(low, high, "cet6", exclude=recent + unspellable)[0]


def settle(db: Session, user: User, entry: dict, correct: bool, mode: str, snapshot: dict | None = None) -> dict:
    """结算一题：更新用户 Rating 并写入流水（由调用方提交事务）。"""
    rated_count = db.scalar(
        select(func.count())
        .select_from(AnswerLog)
        .where(AnswerLog.user_id == user.id, AnswerLog.mode.in_(("ranked", "championship")))
    )
    score = 1.0 if correct else 0.0
    change = rating_engine.rating_change(user.rating, entry["rating"], score, rated_count, mode)
    user.rating = change["rating_after"]
    user.max_rating = max(user.max_rating, user.rating)
    db.add(
        AnswerLog(
            user_id=user.id,
            mode=mode,
            word=entry["word"],
            score=score,
            rating_before=change["rating_before"],
            rating_after=change["rating_after"],
            delta=change["delta"],
            is_rated=True,
            options_json=json.dumps(snapshot, ensure_ascii=False) if snapshot else None,
        )
    )
    return {**change, "rank": rating_engine.rank_info(user.rating)}
