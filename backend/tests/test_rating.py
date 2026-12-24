# AI 辅助生成，见根目录 README.md
import pytest

from app.core import rating_engine as engine
from app.services.word_bank import get_word_bank


def test_round_half_away_from_zero():
    assert [engine.round_half_away_from_zero(v) for v in (2.5, -2.5, 0.5, -0.49)] == [3, -3, 1, 0]


@pytest.mark.parametrize(
    "rating,key",
    [(0, "latrine_rookie"), (1199, "latrine_rookie"), (1200, "martial_novice"), (1899, "jianghu_adept"),
     (1900, "sword_grandmaster"), (2999, "supreme_patriarch"), (9999, "demon_sovereign_ring")],
)
def test_tiers(rating, key):
    assert engine.rank_info(rating)["tier_key"] == key


def test_colors_unique():
    assert len({tier[2] for tier in engine.TIERS}) == 10


def test_k_decay_and_weight():
    assert [engine.base_k(n) for n in (0, 29, 30, 99, 100)] == [40, 40, 24, 24, 16]
    assert engine.rating_change(1900, 1900, 1.0, 0, "championship")["delta"] == 25


def test_floor_and_uncapped():
    change = engine.rating_change(5, 0, 0.0, 0, "ranked")
    assert change["rating_after"] == 0 and change["delta"] == -5
    assert engine.rating_change(4500, 800, 1.0, 200, "ranked")["delta"] == 1
    assert engine.rating_change(4500, 800, 0.0, 200, "ranked")["delta"] == -16
    assert engine.rating_change(6000, 3500, 0.5, 200, "ranked")["rating_after"] < 6000


def test_performance_rating():
    results = [(1500, 1.0), (1500, 0.0)]
    assert engine.performance_rating(results) == 1500
    assert engine.performance_rating([(2000, 1.0)] * 15) == 2300
    assert engine.performance_rating([(800, 0.0)] * 15) == 500


def test_vocab_conversion_round_trip():
    estimator = get_word_bank().estimator
    vocab = estimator.center_vocab(1800)
    assert estimator.rating_range(vocab) == {"min": 1730, "max": 1870}
    assert estimator.vocab_range(1000)["max"] < estimator.vocab_range(2000)["max"]
    assert estimator.rating_range(0)["min"] == 0
