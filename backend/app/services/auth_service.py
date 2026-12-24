# AI 辅助生成，见根目录 README.md
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..core.rating_engine import CHAMPIONSHIP_MIN_RATING, rank_info
from ..database import get_db, iso
from ..errors import AppError
from ..models.orm import User
from .word_bank import get_word_bank

# bcrypt_sha256 避免 bcrypt 的 72 字节截断
password_context = CryptContext(schemes=["bcrypt_sha256"])
bearer = HTTPBearer(auto_error=False)


def create_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.jwt_secret, algorithm="HS256")


def user_profile(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "rating": user.rating,
        "max_rating": user.max_rating,
        "is_calibrated": user.is_calibrated,
        "championship_unlocked": user.is_calibrated and user.rating >= CHAMPIONSHIP_MIN_RATING,
        "vocab_estimate": get_word_bank().estimator.vocab_range(user.rating),
        "rank": rank_info(user.rating),
        "created_at": iso(user.created_at),
    }


def register(db: Session, username: str, password: str) -> User:
    user = User(username=username, password_hash=password_context.hash(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise AppError("USERNAME_TAKEN", "用户名已被使用")
    return user


def authenticate(db: Session, username: str, password: str) -> User:
    user = db.scalar(select(User).where(User.username == username))
    db.commit()
    if user is None or not password_context.verify(password, user.password_hash):
        raise AppError("INVALID_CREDENTIALS", "用户名或密码错误")
    return user


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise AppError("UNAUTHORIZED", "请先登录")
    try:
        user_id = int(jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise AppError("UNAUTHORIZED", "登录已失效")
    user = db.get(User, user_id)
    # 立即释放写锁；需要修改数据的接口会重新 refresh
    db.commit()
    if user is None:
        raise AppError("UNAUTHORIZED", "账号不存在")
    return user
