# AI 辅助生成，见根目录 README.md
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.rating_engine import CHAMPIONSHIP_MIN_RATING, rank_info
from ..database import get_db, iso
from ..models.orm import AnswerLog, User
from ..services.auth_service import current_user

router = APIRouter(tags=["profile"])


@router.get("/leaderboard")
def leaderboard(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    championship_only: bool = False,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    conditions = (
        [User.is_calibrated.is_(True), User.rating >= CHAMPIONSHIP_MIN_RATING] if championship_only else []
    )
    total = db.scalar(select(func.count()).select_from(User).where(*conditions))
    offset = (page - 1) * page_size
    users = db.scalars(
        select(User).where(*conditions).order_by(User.rating.desc(), User.id).offset(offset).limit(page_size)
    )
    items = [
        {
            "position": offset + index,
            "user_id": row.id,
            "username": row.username,
            "rating": row.rating,
            "rank": rank_info(row.rating),
            "is_calibrated": row.is_calibrated,
        }
        for index, row in enumerate(users, start=1)
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/profile/rating-history")
def rating_history(
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    logs = db.scalars(
        select(AnswerLog)
        .where(AnswerLog.user_id == user.id, AnswerLog.is_rated.is_(True))
        .order_by(AnswerLog.id.desc())
        .limit(limit)
    )
    return {
        "items": [
            {
                "id": log.id,
                "mode": log.mode,
                "word": log.word,
                "rating_before": log.rating_before,
                "rating_after": log.rating_after,
                "delta": log.delta,
                "created_at": iso(log.created_at),
            }
            for log in logs
        ]
    }
