# AI 辅助生成，见根目录 README.md
from fastapi import APIRouter

from ..config import settings
from ..database import iso, utcnow
from ..services.word_bank import get_word_bank

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "word_count": len(get_word_bank().words),
        "ai_enabled": settings.ai_enabled,
        "timestamp": iso(utcnow()),
    }
