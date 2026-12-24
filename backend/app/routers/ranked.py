# AI 辅助生成，见根目录 README.md
"""巅峰赛（四选一）与巅峰万强赛（按释义拼写）。"""

import re

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.rating_engine import CHAMPIONSHIP_MIN_RATING
from ..database import get_db
from ..errors import AppError
from ..models.orm import User
from ..models.schemas import ChampionshipAnswerRequest, EmptyRequest, RankedAnswerRequest, RankedStartRequest
from ..services import duel_service, session_service
from ..services.auth_service import current_user
from ..services.word_bank import get_word_bank

router = APIRouter(tags=["ranked"])


def _require_calibrated(user: User) -> None:
    if not user.is_calibrated:
        raise AppError("PLACEMENT_REQUIRED", "请先完成定级赛")


def _require_championship(user: User) -> None:
    _require_calibrated(user)
    if user.rating < CHAMPIONSHIP_MIN_RATING:
        raise AppError("RATING_TOO_LOW", f"Rating 达到 {CHAMPIONSHIP_MIN_RATING} 后解锁万强赛")


@router.post("/ranked/start", status_code=201)
def start_ranked(body: RankedStartRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    _require_calibrated(user)
    book = body.book_id.value
    # 未作答的题目原样返回，不能靠重开跳题
    for session, payload in session_service.pending(db, user, "ranked"):
        if payload["book_id"] == book:
            break
    else:
        entry = duel_service.pick_ranked_word(db, user, book)
        options, correct = duel_service.build_options(entry)
        payload = {"book_id": book, "word": entry["word"], "options": options, "correct_option_id": correct}
        session = session_service.create(db, user, "ranked", payload)
        db.commit()

    entry = get_word_bank().get(payload["word"])
    return {
        "match_id": session.id,
        "word": entry["word"],
        "word_rating": entry["rating"],
        "us_phonetic": entry["us_phonetic"],
        "uk_phonetic": entry["uk_phonetic"],
        "options": payload["options"],
    }


@router.post("/ranked/answer")
def answer_ranked(body: RankedAnswerRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    session, payload = session_service.load(db, user, body.match_id, "ranked")
    entry = get_word_bank().get(payload["word"])
    is_correct = body.selected_option_id == payload["correct_option_id"]
    session.is_finished = True
    result = duel_service.settle(db, user, entry, is_correct, "ranked", {k: payload[k] for k in ("options", "correct_option_id")})
    db.commit()
    return {
        "match_id": session.id,
        "is_correct": is_correct,
        "correct_option_id": payload["correct_option_id"],
        "word_detail": entry,
        **result,
    }


@router.post("/championship/start", status_code=201)
def start_championship(_body: EmptyRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.refresh(user)
    _require_championship(user)
    existing = next(session_service.pending(db, user, "championship"), None)
    if existing:
        session, payload = existing
    else:
        payload = {"word": duel_service.pick_championship_word(db, user)["word"]}
        session = session_service.create(db, user, "championship", payload)
        db.commit()

    entry = get_word_bank().get(payload["word"])
    # 释义里若带有原词则遮住
    hide = re.compile(re.escape(entry["word"]), re.IGNORECASE)
    return {
        "match_id": session.id,
        "word_rating": entry["rating"],
        "word_length": len(entry["word"]),
        "first_letter": entry["word"][0],
        "translations": [
            {"type": t.get("type", ""), "translation": hide.sub("___", t["translation"])}
            for t in entry["translations"]
        ],
    }


@router.post("/championship/answer")
def answer_championship(
    body: ChampionshipAnswerRequest, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    db.refresh(user)
    session, payload = session_service.load(db, user, body.match_id, "championship")
    _require_championship(user)
    entry = get_word_bank().get(payload["word"])
    is_correct = body.answer_text.strip().lower() == entry["word"]
    session.is_finished = True
    result = duel_service.settle(db, user, entry, is_correct, "championship")
    db.commit()
    return {
        "match_id": session.id,
        "is_correct": is_correct,
        "expected_word": entry["word"],
        "word_detail": entry,
        **result,
    }
