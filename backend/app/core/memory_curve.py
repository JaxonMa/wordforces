# AI 辅助生成，见根目录 README.md
"""遗忘曲线：熟练度预测 R(t)=exp(-ln2·Δt/稳定度) 与复习调度。"""

import math
from datetime import datetime, timedelta

MASTERED_STABILITY_DAYS = 21
MAX_STABILITY_DAYS = 3650
INITIAL_STABILITY_DAYS = 1.0
LAPSE_STABILITY_DAYS = 0.5


def predicted_familiarity(stability_days: float, last_reviewed_at: datetime, now: datetime) -> float:
    elapsed_days = max(0.0, (now - last_reviewed_at).total_seconds() / 86400)
    return math.exp(-math.log(2) * elapsed_days / stability_days)


def schedule(state: dict | None, judgment: str, now: datetime) -> dict:
    """根据本次判定返回新的记忆状态；state 为 None 表示首次学习。"""
    stability = state["stability_days"] if state else INITIAL_STABILITY_DAYS
    repetition = state["repetition"] if state else 0
    lapses = state["lapses"] if state else 0

    if judgment == "known":
        stability *= 1.5 if repetition == 0 else 2.2
    elif judgment == "fuzzy":
        stability *= 1.15
    else:
        stability = LAPSE_STABILITY_DAYS
        lapses += 1
    stability = min(stability, MAX_STABILITY_DAYS)

    return {
        "stability_days": stability,
        "repetition": repetition + 1,
        "lapses": lapses,
        "last_reviewed_at": now,
        "next_review_at": now + timedelta(days=stability),
    }
