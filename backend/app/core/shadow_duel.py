# AI 辅助生成，见根目录 README.md
"""影子对决：选取约一个月前的基准日并结算胜负。"""

from datetime import date

LOOKBACK_MIN_DAYS = 25
LOOKBACK_TARGET_DAYS = 30
LOOKBACK_MAX_DAYS = 35
MIN_QUESTIONS = 3
MAX_QUESTIONS = 30
SOURCE_MODES = ("placement", "ranked", "championship", "practice")


def select_shadow_date(records: list, today: date) -> tuple[date, list] | None:
    """records 按时间升序，需带 created_at 与 word。

    返回最接近 30 天前且不少于 3 个单词的日期及该日记录；同一单词取当天首次作答。
    """
    days: dict[date, dict] = {}
    for record in records:
        day = record.created_at.date()
        if LOOKBACK_MIN_DAYS <= (today - day).days <= LOOKBACK_MAX_DAYS:
            days.setdefault(day, {}).setdefault(record.word, record)

    candidates = [day for day, words in days.items() if len(words) >= MIN_QUESTIONS]
    if not candidates:
        return None
    best = min(candidates, key=lambda day: (abs((today - day).days - LOOKBACK_TARGET_DAYS), day))
    return best, list(days[best].values())[:MAX_QUESTIONS]


def result(current_correct: int, shadow_correct: int) -> str:
    if current_correct == shadow_correct:
        return "draw"
    return "win" if current_correct > shadow_correct else "lose"
