# AI 辅助生成，见根目录 README.md
"""game_sessions 的读写。题目与作答状态只保存在服务端。"""

import json
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models.orm import GameSession, User


def create(db: Session, user: User, mode: str, payload: dict) -> GameSession:
    session = GameSession(
        id=uuid.uuid4().hex, user_id=user.id, mode=mode, payload_json=json.dumps(payload, ensure_ascii=False)
    )
    db.add(session)
    return session


def save(session: GameSession, payload: dict) -> None:
    session.payload_json = json.dumps(payload, ensure_ascii=False)


def load(db: Session, user: User, session_id: str, mode: str) -> tuple[GameSession, dict]:
    session = db.get(GameSession, session_id)
    if session is None or session.user_id != user.id or session.mode != mode:
        raise AppError("NOT_FOUND", "对局不存在")
    if session.is_finished:
        raise AppError("SESSION_ALREADY_FINISHED", "对局已结束")
    return session, json.loads(session.payload_json)


def pending(db: Session, user: User, mode: str):
    """按创建时间倒序返回未结束的对局。"""
    rows = db.scalars(
        select(GameSession)
        .where(GameSession.user_id == user.id, GameSession.mode == mode, GameSession.is_finished.is_(False))
        .order_by(GameSession.created_at.desc())
    )
    for session in rows:
        yield session, json.loads(session.payload_json)
