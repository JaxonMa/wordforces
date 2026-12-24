# AI 辅助生成，见根目录 README.md
"""定级赛：15 题自适应，结束时按表现分写入 Rating。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core import rating_engine
from ..database import get_db
from ..errors import AppError
from ..models.orm import AnswerLog, User
from ..models.schemas import PlacementAnswerRequest, PlacementStartRequest, SessionRequest
from ..services import session_service
from ..services.auth_service import current_user
from ..services.word_bank import get_word_bank

router = APIRouter(prefix="/placement", tags=["placement"])

QUESTION_COUNT = 15


def _next_word(estimate: float, asked: list[str]) -> str:
    center = min(3500, max(800, estimate))
    return get_word_bank().pick(center - 100, center + 100, exclude=asked)[0]["word"]


def _question(index: int, word: str) -> dict:
    entry = get_word_bank().get(word)
    return {
        "question_index": index,
        "word": word,
        "word_rating": entry["rating"],
        "us_phonetic": entry["us_phonetic"],
        "uk_phonetic": entry["uk_phonetic"],
    }


def _require_uncalibrated(user: User) -> None:
    if user.is_calibrated:
        raise AppError("SESSION_ALREADY_FINISHED", "已完成定级")


@router.post("/start", status_code=201)
def start(body: PlacementStartRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    _require_uncalibrated(user)
    # 有未完成的定级时继续作答，防止反复重开刷题
    existing = next(session_service.pending(db, user, "placement"), None)
    if existing:
        session, payload = existing
    else:
        estimate = min(3500, max(800, body.initial_guess_rating or rating_engine.DEFAULT_INITIAL_RATING))
        payload = {"estimate": estimate, "words": [_next_word(estimate, [])], "scores": []}
        session = session_service.create(db, user, "placement", payload)
        db.commit()

    index = len(payload["scores"])
    return {
        "session_id": session.id,
        "total_questions": QUESTION_COUNT,
        "current_index": index,
        "current_estimated_rating": round(payload["estimate"]),
        "question": _question(index, payload["words"][index]) if index < QUESTION_COUNT else None,
    }


@router.post("/answer")
def answer(body: PlacementAnswerRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    session, payload = session_service.load(db, user, body.session_id, "placement")
    index = len(payload["scores"])
    if body.question_index < index:
        raise AppError("DUPLICATE_SUBMISSION", "本题已作答")
    if body.question_index > index or index >= QUESTION_COUNT:
        raise AppError("VALIDATION_ERROR", "题号不匹配")

    word = get_word_bank().get(payload["words"][index])
    score = rating_engine.SCORE_BY_JUDGMENT[body.judgment.value]
    before = payload["estimate"]
    after = before + rating_engine.placement_step(index, QUESTION_COUNT) * (2 * score - 1)
    after = min(3500, max(400, after))
    payload["scores"].append(score)
    payload["estimate"] = after

    is_completed = index + 1 == QUESTION_COUNT
    next_question = None
    if not is_completed:
        payload["words"].append(_next_word(after, payload["words"]))
        next_question = _question(index + 1, payload["words"][-1])
    session_service.save(session, payload)
    db.commit()

    return {
        "session_id": session.id,
        "answered_index": index,
        "word_detail": word,
        "rating_before": round(before),
        "rating_after": round(after),
        "delta": round(after) - round(before),
        "is_completed": is_completed,
        "next_question": next_question,
    }


@router.post("/finish")
def finish(body: SessionRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    session, payload = session_service.load(db, user, body.session_id, "placement")
    _require_uncalibrated(user)
    scores = payload["scores"]
    if len(scores) < QUESTION_COUNT:
        raise AppError("VALIDATION_ERROR", f"还有 {QUESTION_COUNT - len(scores)} 题未作答")

    bank = get_word_bank()
    result = rating_engine.performance_rating(
        [(bank.get(word)["rating"], score) for word, score in zip(payload["words"], scores)]
    )
    before = user.rating
    user.rating = result
    user.max_rating = result
    user.is_calibrated = True
    session.is_finished = True

    # 基准记录写在首位，随后是逐题记录（供影子对决使用，不计 Rating）
    db.add(
        AnswerLog(
            user_id=user.id, mode="placement", word=None, score=None,
            rating_before=before, rating_after=result, delta=result - before, is_rated=True,
        )
    )
    for word, score in zip(payload["words"], scores):
        db.add(
            AnswerLog(
                user_id=user.id, mode="placement", word=word, score=score,
                rating_before=result, rating_after=result, delta=0,
            )
        )
    db.commit()

    return {
        "session_id": session.id,
        "final_rating": result,
        "performance_rating": result,
        "vocab_estimate": bank.estimator.vocab_range(result),
        "rank": rating_engine.rank_info(result),
        "known_count": scores.count(1.0),
        "fuzzy_count": scores.count(0.5),
        "unknown_count": scores.count(0.0),
    }
