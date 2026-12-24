# AI 辅助生成，见根目录 README.md
"""创建或删除演示账号（含 30 天前的作答记录）。正式上线前执行 delete 并移除本脚本。

    python -m scripts.demo_data create
    python -m scripts.demo_data delete
"""

import json
import sys
from datetime import timedelta

from sqlalchemy import select

from app.core import memory_curve, rating_engine
from app.database import Base, SessionLocal, engine, utcnow
from app.models.orm import AnswerLog, User, UserWordMemory
from app.services.auth_service import password_context
from app.services.duel_service import build_options
from app.services.word_bank import get_word_bank

USERNAME = "demo"
PASSWORD = "demo123456"
START_RATING = 1950


def delete(db) -> bool:
    user = db.scalar(select(User).where(User.username == USERNAME))
    if user is None:
        return False
    db.delete(user)
    db.flush()
    return True


def create(db) -> None:
    delete(db)
    user = User(
        username=USERNAME,
        password_hash=password_context.hash(PASSWORD),
        rating=START_RATING,
        max_rating=START_RATING,
        is_calibrated=True,
    )
    db.add(user)
    db.flush()

    past = utcnow() - timedelta(days=30)
    db.add(
        AnswerLog(
            user_id=user.id, mode="placement", rating_before=rating_engine.DEFAULT_INITIAL_RATING,
            rating_after=START_RATING, delta=START_RATING - rating_engine.DEFAULT_INITIAL_RATING,
            is_rated=True, created_at=past,
        )
    )
    words = get_word_bank().pick(1700, 2100, "cet6", count=12)
    for index, entry in enumerate(words):
        score = 0.0 if index % 3 == 2 else 1.0
        change = rating_engine.rating_change(user.rating, entry["rating"], score, index, "ranked")
        user.rating = change["rating_after"]
        user.max_rating = max(user.max_rating, user.rating)
        options, correct = build_options(entry)
        db.add(
            AnswerLog(
                user_id=user.id, mode="ranked", word=entry["word"], score=score,
                rating_before=change["rating_before"], rating_after=change["rating_after"],
                delta=change["delta"], is_rated=True, created_at=past + timedelta(seconds=index),
                options_json=json.dumps({"options": options, "correct_option_id": correct}, ensure_ascii=False),
            )
        )
        state = memory_curve.schedule(None, "known" if score else "unknown", past)
        db.add(UserWordMemory(user_id=user.id, word=entry["word"], book_id="cet6", **state))


def main() -> None:
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in ("create", "delete"):
        sys.exit("用法: python -m scripts.demo_data create|delete")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if command == "create":
            create(db)
            message = f"已创建演示账号 {USERNAME} / {PASSWORD}"
        else:
            message = "已删除演示账号" if delete(db) else "演示账号不存在"
        db.commit()
    print(message)


if __name__ == "__main__":
    main()
