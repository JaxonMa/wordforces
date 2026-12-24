# AI 辅助生成，见根目录 README.md
from fastapi import APIRouter, Depends, Query

from ..core.rating_engine import rank_info
from ..errors import AppError
from ..models.schemas import WordDetail
from ..services.auth_service import current_user
from ..services.word_bank import get_word_bank

router = APIRouter(tags=["words"])


@router.get("/vocab/convert")
def convert(
    rating: int | None = Query(default=None, ge=0, le=100000),
    vocab_size: int | None = Query(default=None, ge=0, le=1000000),
):
    if (rating is None) == (vocab_size is None):
        raise AppError("VALIDATION_ERROR", "rating 与 vocab_size 必须且只能提供一个")
    estimator = get_word_bank().estimator
    if rating is not None:
        return {
            "direction": "rating_to_vocab",
            "input_value": rating,
            "vocab_range": estimator.vocab_range(rating),
            "rating_range": None,
            "rank": rank_info(rating),
        }
    return {
        "direction": "vocab_to_rating",
        "input_value": vocab_size,
        "vocab_range": None,
        "rating_range": estimator.rating_range(vocab_size),
        "rank": rank_info(estimator.center_rating(vocab_size)),
    }


@router.get("/words/{word}", response_model=WordDetail, dependencies=[Depends(current_user)])
def word_detail(word: str):
    entry = get_word_bank().get(word)
    if entry is None:
        raise AppError("NOT_FOUND", "词库中没有该单词")
    return entry
