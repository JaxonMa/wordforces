# AI 辅助生成，见根目录 README.md
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..core.rating_engine import DEFAULT_INITIAL_RATING
from ..database import Base, utcnow


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    rating: Mapped[int] = mapped_column(default=DEFAULT_INITIAL_RATING)
    max_rating: Mapped[int] = mapped_column(default=DEFAULT_INITIAL_RATING)
    is_calibrated: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class AnswerLog(Base):
    __tablename__ = "answer_logs"
    __table_args__ = (Index("ix_answer_logs_user_time", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    mode: Mapped[str] = mapped_column(String(16))
    # 定级结算的基准记录没有单词
    word: Mapped[str | None] = mapped_column(String(64))
    score: Mapped[float | None]
    rating_before: Mapped[int]
    rating_after: Mapped[int]
    delta: Mapped[int]
    # 是否改变了用户 Rating，只有这类记录进入 Rating 历史
    is_rated: Mapped[bool] = mapped_column(default=False)
    options_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class GameSession(Base):
    __tablename__ = "game_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    mode: Mapped[str] = mapped_column(String(16))
    is_finished: Mapped[bool] = mapped_column(default=False)
    payload_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class UserWordMemory(Base):
    __tablename__ = "user_word_memory"
    __table_args__ = (UniqueConstraint("user_id", "word"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    word: Mapped[str] = mapped_column(String(64))
    book_id: Mapped[str] = mapped_column(String(8))
    stability_days: Mapped[float]
    repetition: Mapped[int] = mapped_column(default=0)
    lapses: Mapped[int] = mapped_column(default=0)
    last_reviewed_at: Mapped[datetime]
    next_review_at: Mapped[datetime]
