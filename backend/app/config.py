# AI 辅助生成，见根目录 README.md
"""读取 backend/.env 配置。"""

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR.parent / "data"
STATIC_DIR = BACKEND_DIR / "static"

load_dotenv(BACKEND_DIR / ".env")


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./wordforces.db")
    # 相对路径固定到 backend/，与启动目录无关
    if url.startswith("sqlite:///./"):
        return f"sqlite:///{BACKEND_DIR / url.removeprefix('sqlite:///./')}"
    return url


@dataclass
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    database_url: str = field(default_factory=_database_url)
    jwt_secret: str = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))
    cors_origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
            if origin.strip()
        ]
    )
    ai_enabled: bool = os.getenv("AI_ENABLED", "false").lower() == "true"
    llm_base_url: str = os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    llm_model: str = os.getenv("LLM_MODEL", "qwen2.5:3b")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_timeout: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "60"))
    image_base_url: str = os.getenv("IMAGE_GEN_BASE_URL", "http://127.0.0.1:7860")
    image_timeout: float = float(os.getenv("IMAGE_GEN_TIMEOUT_SECONDS", "180"))


settings = Settings()
