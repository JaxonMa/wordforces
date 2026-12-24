# AI 辅助生成，见根目录 README.md
"""Codeforces 风格 Rating、定级表现分与十段位映射。"""

import math

DEFAULT_INITIAL_RATING = 1500
MIN_USER_RATING = 0
CHAMPIONSHIP_MIN_RATING = 1900
WORD_MAX_RATING = 3500

SCORE_BY_JUDGMENT = {"known": 1.0, "fuzzy": 0.5, "unknown": 0.0}
MODE_WEIGHT = {"ranked": 1.0, "championship": 1.25}

# (tier_key, tier_name, color_hex, min_rating)
TIERS = [
    ("latrine_rookie", "初出茅厕", "#64748B", 0),
    ("martial_novice", "武力小白", "#16A34A", 1200),
    ("ordinary_warrior", "普通武师", "#0891B2", 1400),
    ("jianghu_adept", "江湖好手", "#2563EB", 1600),
    ("sword_grandmaster", "剑客宗师", "#7C3AED", 1900),
    ("peerless_sword_saint", "无双剑圣", "#C026D3", 2100),
    ("young_martial_immortal", "少年武仙", "#D97706", 2300),
    ("young_martial_god", "少年武神", "#EA580C", 2400),
    ("supreme_patriarch", "无上祖师", "#DC2626", 2600),
    ("demon_sovereign_ring", "魔尊六道仙人RING", "#18181B", 3000),
]


def rank_info(rating: int) -> dict:
    index = max(i for i, tier in enumerate(TIERS) if i == 0 or rating >= tier[3])
    key, name, color, minimum = TIERS[index]
    maximum = TIERS[index + 1][3] - 1 if index + 1 < len(TIERS) else None
    return {"tier_key": key, "tier_name": name, "color_hex": color, "min_rating": minimum, "max_rating": maximum}


def round_half_away_from_zero(value: float) -> int:
    return int(math.copysign(math.floor(abs(value) + 0.5), value))


def expected_score(user_rating: float, word_rating: float) -> float:
    return 1.0 / (1.0 + 10 ** ((word_rating - user_rating) / 400))


def base_k(rated_count: int) -> int:
    if rated_count < 30:
        return 40
    if rated_count < 100:
        return 24
    return 16


def rating_change(rating: int, word_rating: int, score: float, rated_count: int, mode: str) -> dict:
    expected = expected_score(rating, word_rating)
    k_factor = base_k(rated_count) * MODE_WEIGHT[mode]
    raw = round_half_away_from_zero(k_factor * (score - expected))
    # 超过词库最高分后期望值趋近 1，保证每题仍有 ±1
    if rating > WORD_MAX_RATING:
        if score == 1.0:
            raw = max(raw, 1)
        elif score == 0.0:
            raw = min(raw, -1)
    after = max(MIN_USER_RATING, rating + raw)
    return {
        "rating_before": rating,
        "rating_after": after,
        "delta": after - rating,
        "expected_score": round(expected, 4),
        "k_factor": k_factor,
    }


def placement_step(index: int, total: int) -> float:
    """定级步长：首题 120，末题 40，线性衰减。"""
    return 120 - 80 * index / (total - 1)


def performance_rating(results: list[tuple[int, float]]) -> int:
    """在钳位区间内二分求解：期望得分总和 = 实际得分总和。"""
    ratings = [rating for rating, _ in results]
    low = max(400, min(ratings) - 300)
    high = min(WORD_MAX_RATING, max(ratings) + 300)
    actual = sum(score for _, score in results)
    if actual >= len(results):
        return high
    if actual <= 0:
        return low

    left, right = float(low), float(high)
    for _ in range(50):
        mid = (left + right) / 2
        if sum(expected_score(mid, rating) for rating in ratings) < actual:
            left = mid
        else:
            right = mid
    return round_half_away_from_zero((left + right) / 2)
