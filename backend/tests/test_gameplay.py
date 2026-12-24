# AI 辅助生成，见根目录 README.md
from datetime import datetime, timedelta

from app.core import memory_curve
from app.database import SessionLocal, utcnow
from app.models.orm import UserWordMemory
from app.services.word_bank import get_word_bank


def code(response):
    return response.json()["error"]["code"]


def test_locks(client, new_user):
    headers, _ = new_user()
    assert code(client.post("/api/v1/ranked/start", json={}, headers=headers)) == "PLACEMENT_REQUIRED"
    assert code(client.post("/api/v1/championship/start", json={}, headers=headers)) == "PLACEMENT_REQUIRED"
    headers, _ = new_user(rating=1899)
    response = client.post("/api/v1/championship/start", json={}, headers=headers)
    assert response.status_code == 403 and code(response) == "RATING_TOO_LOW"


def test_ranked(client, new_user):
    headers, _ = new_user(rating=1500)
    match = client.post("/api/v1/ranked/start", json={"book_id": "cet4"}, headers=headers).json()
    assert [o["option_id"] for o in match["options"]] == list("ABCD")
    assert len({o["translation"] for o in match["options"]}) == 4
    assert "cet4" in get_word_bank().get(match["word"])["books"]
    again = client.post("/api/v1/ranked/start", json={"book_id": "cet4"}, headers=headers).json()
    assert again["match_id"] == match["match_id"]

    payload = {"match_id": match["match_id"], "selected_option_id": "A"}
    result = client.post("/api/v1/ranked/answer", json=payload, headers=headers).json()
    assert result["is_correct"] == (result["correct_option_id"] == "A")
    assert result["rating_before"] + result["delta"] == result["rating_after"]
    assert result["k_factor"] == 40
    assert code(client.post("/api/v1/ranked/answer", json=payload, headers=headers)) == "SESSION_ALREADY_FINISHED"
    history = client.get("/api/v1/profile/rating-history", headers=headers).json()["items"]
    assert history[0]["word"] == match["word"]


def test_championship(client, new_user):
    headers, _ = new_user(rating=2000)
    match = client.post("/api/v1/championship/start", json={}, headers=headers).json()
    words = [
        w for w in get_word_bank().pools["cet6"]
        if len(w["word"]) == match["word_length"] and w["word"].startswith(match["first_letter"])
    ]
    assert words and match["translations"]
    result = client.post(
        "/api/v1/championship/answer", json={"match_id": match["match_id"], "answer_text": "zzz"}, headers=headers
    ).json()
    assert not result["is_correct"] and result["delta"] < 0 and result["k_factor"] == 50

    match = client.post("/api/v1/championship/start", json={}, headers=headers).json()
    assert match.get("match_id")


def test_memory_schedule():
    now = datetime(2026, 1, 1)
    first = memory_curve.schedule(None, "known", now)
    assert first["stability_days"] == 1.5 and first["next_review_at"] == now + timedelta(days=1.5)
    second = memory_curve.schedule(first, "known", now)
    assert round(second["stability_days"], 2) == 3.3
    assert round(memory_curve.schedule(second, "fuzzy", now)["stability_days"], 3) == 3.795
    lapsed = memory_curve.schedule(second, "unknown", now)
    assert lapsed["stability_days"] == 0.5 and lapsed["lapses"] == 1
    assert memory_curve.predicted_familiarity(2, now, now + timedelta(days=2)) == 0.5


def test_practice_queue_and_stats(client, new_user):
    headers, user = new_user(rating=1500)
    queue = client.get("/api/v1/practice/queue?book_id=cet4&limit=5", headers=headers).json()
    assert queue["new_count"] == 5 and queue["due_count"] == 0
    word = queue["items"][0]["word_detail"]["word"]
    review = client.post(
        "/api/v1/practice/review", json={"word": word, "book_id": "cet4", "judgment": "known"}, headers=headers
    ).json()
    assert review["stability_days"] == 1.5 and review["repetition"] == 1

    with SessionLocal() as db:
        memory = db.query(UserWordMemory).filter_by(user_id=user["id"]).one()
        memory.last_reviewed_at = utcnow() - timedelta(days=3)
        memory.next_review_at = utcnow() - timedelta(days=1)
        db.commit()
    queue = client.get("/api/v1/practice/queue?book_id=cet4&limit=5", headers=headers).json()
    assert queue["due_count"] == 1 and queue["items"][0]["is_review"]
    assert abs(queue["items"][0]["predicted_familiarity"] - 0.25) < 0.01
    stats = client.get("/api/v1/practice/stats", headers=headers).json()
    assert stats["total_learned"] == stats["due_now"] == 1 and stats["by_book"]["cet4"]["learned"] == 1
    assert client.get("/api/v1/auth/me", headers=headers).json()["rating"] == 1500


def test_leaderboard_and_word(client, new_user):
    headers, _ = new_user(rating=3100)
    board = client.get("/api/v1/leaderboard?championship_only=true&page_size=5", headers=headers).json()
    assert board["items"][0]["position"] == 1 and board["items"][0]["rating"] >= 1900
    assert client.get("/api/v1/words/Abandon", headers=headers).json()["word"] == "abandon"
    assert code(client.get("/api/v1/words/qwertyuiop", headers=headers)) == "NOT_FOUND"
    assert client.get("/api/v1/leaderboard?page_size=101", headers=headers).status_code == 400


def test_shadow_date_selection():
    from types import SimpleNamespace

    from app.core import shadow_duel

    today = datetime(2026, 2, 28).date()

    def day(age, words):
        created = datetime(2026, 2, 28) - timedelta(days=age)
        return [SimpleNamespace(created_at=created, word=w) for w in words]

    records = day(36, "abc") + day(33, "abc") + day(30, "ab") + day(28, "abca") + day(10, "abc")
    best, chosen = shadow_duel.select_shadow_date(records, today)
    assert (today - best).days == 28 and [r.word for r in chosen] == list("abc")
    assert shadow_duel.select_shadow_date(day(24, "abc"), today) is None
