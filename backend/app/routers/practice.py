# AI 辅助生成，见根目录 README.md
"""练习战：不影响 Rating，按记忆曲线安排复习。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import memory_curve, rating_engine
from ..database import get_db, iso, utcnow
from ..errors import AppError
from ..models.orm import AnswerLog, User, UserWordMemory
from ..models.schemas import BookId, PracticeReviewRequest
from ..services.auth_service import current_user
from ..services.word_bank import BOOKS, get_word_bank

router = APIRouter(prefix="/practice", tags=["practice"])


def _memories(db: Session, user: User) -> list[UserWordMemory]:
    rows = list(
        db.scalars(
            select(UserWordMemory)
            .where(UserWordMemory.user_id == user.id)
            .order_by(UserWordMemory.next_review_at)
        )
    )
    db.commit()
    return rows


def _familiarity(memory: UserWordMemory, now) -> float:
    return memory_curve.predicted_familiarity(memory.stability_days, memory.last_reviewed_at, now)


@router.get("/queue")
def queue(
    book_id: BookId = BookId.all,
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    bank = get_word_bank()
    now = utcnow()
    book_words = {w["word"] for w in bank.pools[book_id.value]}
    memories = _memories(db, user)
    due = [m for m in memories if m.word in book_words and m.next_review_at <= now]

    items = [
        {
            "word_detail": bank.get(m.word),
            "is_review": True,
            "predicted_familiarity": round(_familiarity(m, now), 4),
            "stability_days": round(m.stability_days, 2),
            "repetition": m.repetition,
            "last_reviewed_at": iso(m.last_reviewed_at),
        }
        for m in due[:limit]
    ]

    center = min(3400, max(900, user.rating))
    new_words = bank.pick(
        center - 200, center + 200, book_id.value, exclude=[m.word for m in memories], count=limit - len(items)
    )
    items += [
        {
            "word_detail": entry,
            "is_review": False,
            "predicted_familiarity": 0.0,
            "stability_days": None,
            "repetition": 0,
            "last_reviewed_at": None,
        }
        for entry in new_words
    ]
    return {"book_id": book_id.value, "due_count": len(due), "new_count": len(new_words), "items": items}


@router.post("/review")
def review(body: PracticeReviewRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    entry = get_word_bank().get(body.word)
    if entry is None or (body.book_id != BookId.all and body.book_id.value not in entry["books"]):
        raise AppError("NOT_FOUND", "词库中没有该单词")

    db.refresh(user)
    memory = db.scalar(
        select(UserWordMemory).where(UserWordMemory.user_id == user.id, UserWordMemory.word == entry["word"])
    )
    state = None
    if memory is None:
        memory = UserWordMemory(user_id=user.id, word=entry["word"], book_id=body.book_id.value)
        db.add(memory)
    else:
        state = {
            "stability_days": memory.stability_days,
            "repetition": memory.repetition,
            "lapses": memory.lapses,
        }
    for name, value in memory_curve.schedule(state, body.judgment.value, utcnow()).items():
        setattr(memory, name, value)
    db.add(
        AnswerLog(
            user_id=user.id,
            mode="practice",
            word=entry["word"],
            score=rating_engine.SCORE_BY_JUDGMENT[body.judgment.value],
            rating_before=user.rating,
            rating_after=user.rating,
            delta=0,
        )
    )
    db.commit()
    return {
        "word": memory.word,
        "predicted_familiarity_after": 1.0,
        "stability_days": round(memory.stability_days, 2),
        "repetition": memory.repetition,
        "lapses": memory.lapses,
        "next_review_at": iso(memory.next_review_at),
    }


@router.get("/stats")
def stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    bank = get_word_bank()
    now = utcnow()
    memories = _memories(db, user)
    by_book = {book: {"learned": 0, "mastered": 0} for book in BOOKS}
    for memory in memories:
        entry = bank.get(memory.word)
        for book in entry["books"] if entry else []:
            by_book[book]["learned"] += 1
            if memory.stability_days >= memory_curve.MASTERED_STABILITY_DAYS:
                by_book[book]["mastered"] += 1
    average = sum(_familiarity(m, now) for m in memories) / len(memories) if memories else 0.0
    return {
        "total_learned": len(memories),
        "due_now": sum(1 for m in memories if m.next_review_at <= now),
        "average_familiarity": round(average, 4),
        "by_book": by_book,
    }
