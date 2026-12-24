# AI 辅助生成，见根目录 README.md
"""AI 诊断、助记、语境填空与生图。"""

import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..core.rating_engine import rank_info
from ..database import get_db
from ..errors import AppError
from ..models.orm import AnswerLog, User
from ..models.schemas import BookId, EmptyRequest, QuizRequest, WordRequest
from ..services import ai_service
from ..services.auth_service import current_user
from ..services.duel_service import meaning
from ..services.word_bank import BOOKS, get_word_bank

router = APIRouter(prefix="/ai", tags=["ai"])


class Diagnosis(BaseModel):
    summary: str
    strengths: list[str]
    weaknesses: list[str]
    recommended_book: BookId


class Mnemonic(BaseModel):
    explanation: str
    humor_story: str


class Blank(BaseModel):
    index: int
    expected_word: str
    hint: str


class Quiz(BaseModel):
    story_passage: str
    blanks: list[Blank]


def _entry(word: str) -> dict:
    entry = get_word_bank().get(word)
    if entry is None:
        raise AppError("NOT_FOUND", f"词库中没有单词 {word}")
    return entry


@router.post("/diagnose")
def diagnose(_body: EmptyRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ai_service.require_enabled()
    logs = db.execute(
        select(AnswerLog.word, AnswerLog.score)
        .where(AnswerLog.user_id == user.id, AnswerLog.word.is_not(None))
        .order_by(AnswerLog.id.desc())
        .limit(200)
    ).all()
    # 调用模型前释放写锁
    db.commit()

    by_book = {book: {"answered": 0, "score": 0.0} for book in BOOKS}
    for word, score in logs:
        entry = get_word_bank().get(word)
        for book in entry["books"] if entry else []:
            by_book[book]["answered"] += 1
            by_book[book]["score"] += score
    data = {
        "rating": user.rating,
        "rank": rank_info(user.rating)["tier_name"],
        "vocab_estimate": get_word_bank().estimator.vocab_range(user.rating),
        "by_book": by_book,
        "recent_wrong": [w for w, s in logs if s < 1][:30],
        "recent_right": [w for w, s in logs if s == 1][:30],
    }
    result = ai_service.chat_json(
        "根据下列背词数据给出诊断。输出字段：summary(不超过80字), strengths(字符串数组), "
        "weaknesses(字符串数组), recommended_book(cet4/cet6/ielts/toefl/all 之一)。\n"
        + json.dumps(data, ensure_ascii=False),
        Diagnosis,
    )
    return {**result.model_dump(mode="json"), "model_name": settings.llm_model}


@router.post("/mnemonic")
def mnemonic(body: WordRequest, user: User = Depends(current_user)):
    entry = _entry(body.word)
    result = ai_service.chat_json(
        f"单词 {entry['word']}，释义：{meaning(entry)}。输出字段："
        "explanation(词根词缀或记忆要点，不超过80字), humor_story(一个帮助记忆的幽默短故事，不超过120字)。",
        Mnemonic,
    )
    return {"word": entry["word"], **result.model_dump(), "model_name": settings.llm_model}


@router.post("/quiz")
def quiz(body: QuizRequest, user: User = Depends(current_user)):
    entries = [_entry(word) for word in body.target_words]
    words = {e["word"]: meaning(e) for e in entries}
    style = "武侠" if body.style == "wuxia" else body.style
    result = ai_service.chat_json(
        f"用{style}风格写一段英文短文，每个目标单词恰好挖空一次，空格写成 ___1___、___2___。"
        "短文中不得出现目标单词本身。输出字段：story_passage(字符串), "
        "blanks(数组，元素含 index(从1开始的整数), expected_word, hint(中文释义))。\n"
        + json.dumps(words, ensure_ascii=False),
        Quiz,
    )
    valid = all(
        b.expected_word.lower() in words and f"___{b.index}___" in result.story_passage for b in result.blanks
    )
    if not result.blanks or not valid:
        raise AppError("AI_SERVICE_UNAVAILABLE", "AI 返回的题目无效，请重试")
    return {**result.model_dump(), "model_name": settings.llm_model}


@router.post("/word-image")
def word_image(body: WordRequest, user: User = Depends(current_user)):
    entry = _entry(body.word)
    context = entry["sentences"][0]["sentence"] if entry["sentences"] else entry["word"]
    prompt = f"simple clear illustration of the meaning of '{entry['word']}', scene: {context}, flat colors"
    return {
        "word": entry["word"],
        "image_url": ai_service.generate_image(prompt),
        "prompt_used": prompt,
        "model_name": ai_service.IMAGE_MODEL_NAME,
    }
