# AI 辅助生成，见根目录 README.md
"""影子对决：重做约一个月前的题目，与当时的正确题数比较。不影响 Rating。"""

import json
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import shadow_duel
from ..database import get_db, utcnow
from ..errors import AppError
from ..models.orm import AnswerLog, User
from ..models.schemas import DuelAnswerRequest, DuelFinishRequest, EmptyRequest
from ..services import duel_service, session_service
from ..services.auth_service import current_user
from ..services.word_bank import get_word_bank

router = APIRouter(prefix="/shadow-duel", tags=["shadow-duel"])

UNAVAILABLE_REASON = (
    f"{shadow_duel.LOOKBACK_MIN_DAYS}–{shadow_duel.LOOKBACK_MAX_DAYS} 天前没有同一天至少 "
    f"{shadow_duel.MIN_QUESTIONS} 个单词的作答记录"
)


def _find_shadow(db: Session, user: User):
    now = utcnow()
    records = db.scalars(
        select(AnswerLog)
        .where(
            AnswerLog.user_id == user.id,
            AnswerLog.word.is_not(None),
            AnswerLog.mode.in_(shadow_duel.SOURCE_MODES),
            AnswerLog.created_at >= now - timedelta(days=shadow_duel.LOOKBACK_MAX_DAYS + 1),
        )
        .order_by(AnswerLog.id)
    )
    bank = get_word_bank()
    return shadow_duel.select_shadow_date([r for r in records if bank.get(r.word)], now.date())


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    found = _find_shadow(db, user)
    if found is None:
        return {
            "status": "unavailable",
            "shadow_date": None,
            "shadow_question_count": None,
            "shadow_correct_count": None,
            "unavailable_reason": UNAVAILABLE_REASON,
        }
    day, records = found
    return {
        "status": "available",
        "shadow_date": day.isoformat(),
        "shadow_question_count": len(records),
        "shadow_correct_count": sum(r.score == 1.0 for r in records),
        "unavailable_reason": None,
    }


@router.post("/start", status_code=201)
def start(_body: EmptyRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    found = _find_shadow(db, user)
    if found is None:
        raise AppError("SHADOW_UNAVAILABLE", UNAVAILABLE_REASON)
    day, records = found

    snapshot, questions = [], []
    for index, record in enumerate(records):
        entry = get_word_bank().get(record.word)
        if record.options_json:
            stored = json.loads(record.options_json)
            options, correct = stored["options"], stored["correct_option_id"]
        else:
            options, correct = duel_service.build_options(entry)
        snapshot.append(
            {"word": entry["word"], "correct_option_id": correct, "shadow_was_correct": record.score == 1.0}
        )
        questions.append(
            {
                "question_index": index,
                "word": entry["word"],
                "word_rating": entry["rating"],
                "us_phonetic": entry["us_phonetic"],
                "uk_phonetic": entry["uk_phonetic"],
                "options": options,
            }
        )

    session = session_service.create(
        db, user, "shadow_duel", {"shadow_date": day.isoformat(), "questions": snapshot, "answers": {}}
    )
    db.commit()
    return {
        "duel_id": session.id,
        "shadow_date": day.isoformat(),
        "total_questions": len(questions),
        "questions": questions,
    }


@router.post("/answer")
def answer(body: DuelAnswerRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    session, payload = session_service.load(db, user, body.duel_id, "shadow_duel")
    if body.question_index >= len(payload["questions"]):
        raise AppError("VALIDATION_ERROR", "题号超出范围")
    key = str(body.question_index)
    if key in payload["answers"]:
        raise AppError("DUPLICATE_SUBMISSION", "本题已作答")

    question = payload["questions"][body.question_index]
    is_correct = body.selected_option_id == question["correct_option_id"]
    payload["answers"][key] = is_correct
    session_service.save(session, payload)
    db.add(
        AnswerLog(
            user_id=user.id,
            mode="shadow_duel",
            word=question["word"],
            score=1.0 if is_correct else 0.0,
            rating_before=user.rating,
            rating_after=user.rating,
            delta=0,
        )
    )
    db.commit()
    return {
        "duel_id": session.id,
        "question_index": body.question_index,
        "is_correct": is_correct,
        "correct_option_id": question["correct_option_id"],
        "shadow_was_correct": question["shadow_was_correct"],
    }


@router.post("/finish")
def finish(body: DuelFinishRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    session, payload = session_service.load(db, user, body.duel_id, "shadow_duel")
    total = len(payload["questions"])
    if len(payload["answers"]) < total:
        raise AppError("VALIDATION_ERROR", f"还有 {total - len(payload['answers'])} 题未作答")
    current = sum(payload["answers"].values())
    shadow = sum(q["shadow_was_correct"] for q in payload["questions"])
    session.is_finished = True
    db.commit()
    return {
        "duel_id": session.id,
        "shadow_date": payload["shadow_date"],
        "total_questions": total,
        "current_correct_count": current,
        "shadow_correct_count": shadow,
        "result": shadow_duel.result(current, shadow),
    }
