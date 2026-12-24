# AI 辅助生成，见根目录 README.md
"""词汇量与 Rating 的双向区间换算。"""

import math
from collections import Counter

from .rating_engine import expected_score

BASE_VOCAB = 1000
RATING_HALF_WIDTH = 70
MAX_SEARCH_RATING = 5000


class VocabEstimator:
    def __init__(self, word_ratings):
        self._histogram = Counter(word_ratings)

    def center_vocab(self, rating: float) -> float:
        return BASE_VOCAB + sum(
            count * expected_score(rating, word_rating) for word_rating, count in self._histogram.items()
        )

    def vocab_range(self, rating: float) -> dict:
        center = self.center_vocab(rating)
        return {"min": math.floor(0.92 * center), "max": math.ceil(1.08 * center)}

    def center_rating(self, vocab_size: float) -> int:
        low, high = 0.0, float(MAX_SEARCH_RATING)
        for _ in range(50):
            mid = (low + high) / 2
            if self.center_vocab(mid) < vocab_size:
                low = mid
            else:
                high = mid
        return round((low + high) / 2)

    def rating_range(self, vocab_size: float) -> dict:
        center = self.center_rating(vocab_size)
        return {"min": max(0, center - RATING_HALF_WIDTH), "max": center + RATING_HALF_WIDTH}
