# AI 辅助生成，见根目录 README.md
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class BookId(str, Enum):
    cet4 = "cet4"
    cet6 = "cet6"
    ielts = "ielts"
    toefl = "toefl"
    all = "all"


class Judgment(str, Enum):
    known = "known"
    fuzzy = "fuzzy"
    unknown = "unknown"


class RankInfo(BaseModel):
    tier_key: str
    tier_name: str
    color_hex: str
    min_rating: int
    max_rating: int | None


class Range(BaseModel):
    min: int
    max: int


class UserProfile(BaseModel):
    id: int
    username: str
    rating: int
    max_rating: int
    is_calibrated: bool
    championship_unlocked: bool
    vocab_estimate: Range
    rank: RankInfo
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class Translation(BaseModel):
    type: str
    translation: str


class Phrase(BaseModel):
    phrase: str
    translation: str


class Sentence(BaseModel):
    sentence: str
    translation: str


class WordDetail(BaseModel):
    word: str
    rating: int
    books: list[str]
    us_phonetic: str | None
    uk_phonetic: str | None
    translations: list[Translation]
    phrases: list[Phrase]
    sentences: list[Sentence]


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)

    @field_validator("username")
    @classmethod
    def no_surrounding_space(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("用户名首尾不能有空格")
        return value


class LoginRequest(BaseModel):
    username: str = Field(max_length=32)
    password: str = Field(max_length=64)


class EmptyRequest(BaseModel):
    pass


class PlacementStartRequest(BaseModel):
    initial_guess_rating: int | None = Field(default=None, ge=0, le=5000)


class PlacementAnswerRequest(BaseModel):
    session_id: str
    question_index: int = Field(ge=0)
    judgment: Judgment


class SessionRequest(BaseModel):
    session_id: str


class RankedStartRequest(BaseModel):
    book_id: BookId = BookId.all


class RankedAnswerRequest(BaseModel):
    match_id: str
    selected_option_id: str = Field(pattern="^[A-D]$")


class ChampionshipAnswerRequest(BaseModel):
    match_id: str
    answer_text: str = Field(max_length=64)


class PracticeReviewRequest(BaseModel):
    word: str = Field(max_length=64)
    book_id: BookId
    judgment: Judgment


class DuelAnswerRequest(BaseModel):
    duel_id: str
    question_index: int = Field(ge=0)
    selected_option_id: str = Field(pattern="^[A-D]$")


class DuelFinishRequest(BaseModel):
    duel_id: str


class WordRequest(BaseModel):
    word: str = Field(min_length=1, max_length=64)


class QuizRequest(BaseModel):
    target_words: list[str] = Field(min_length=1, max_length=10)
    style: str = Field(default="wuxia", max_length=32)
