# AI 辅助生成，见根目录 README.md
from datetime import datetime, timezone

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.database_url, connect_args={"check_same_thread": False, "timeout": 30})


# 所有事务以 BEGIN IMMEDIATE 开启：读-改-写期间持有写锁，避免并发重复结算
@event.listens_for(engine, "connect")
def _on_connect(dbapi_connection, _record):
    dbapi_connection.isolation_level = None
    dbapi_connection.execute("PRAGMA journal_mode=WAL")
    dbapi_connection.execute("PRAGMA foreign_keys=ON")


@event.listens_for(engine, "begin")
def _on_begin(connection):
    connection.exec_driver_sql("BEGIN IMMEDIATE")


SessionLocal = sessionmaker(engine, expire_on_commit=False)


def utcnow() -> datetime:
    """数据库统一存储不带时区的 UTC 时间。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(value: datetime | None) -> str | None:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


def get_db():
    with SessionLocal() as session:
        yield session
