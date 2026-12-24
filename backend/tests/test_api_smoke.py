# AI 辅助生成，见根目录 README.md
"""端到端冒烟：影子对决、AI 降级与模拟 AI 服务。"""

import base64
import json

import pytest

from app.config import settings
from app.database import SessionLocal
from app.services import ai_service
from scripts import demo_data


def code(response):
    return response.json()["error"]["code"]


@pytest.fixture
def demo(client):
    with SessionLocal() as db:
        demo_data.create(db)
        db.commit()
    login = client.post(
        "/api/v1/auth/login", json={"username": demo_data.USERNAME, "password": demo_data.PASSWORD}
    ).json()
    yield {"Authorization": f"Bearer {login['access_token']}"}
    with SessionLocal() as db:
        demo_data.delete(db)
        db.commit()


def test_shadow_unavailable(client, new_user):
    headers, _ = new_user(rating=1500)
    status = client.get("/api/v1/shadow-duel/status", headers=headers).json()
    assert status["status"] == "unavailable" and status["shadow_date"] is None
    assert code(client.post("/api/v1/shadow-duel/start", json={}, headers=headers)) == "SHADOW_UNAVAILABLE"


def test_shadow_duel(client, demo):
    status = client.get("/api/v1/shadow-duel/status", headers=demo).json()
    assert status["status"] == "available"
    assert (status["shadow_question_count"], status["shadow_correct_count"]) == (12, 8)
    before = client.get("/api/v1/auth/me", headers=demo).json()["rating"]

    duel = client.post("/api/v1/shadow-duel/start", json={}, headers=demo).json()
    duel_id = duel["duel_id"]
    assert duel["total_questions"] == 12
    early = client.post("/api/v1/shadow-duel/finish", json={"duel_id": duel_id}, headers=demo)
    assert early.status_code == 400

    correct = 0
    for question in duel["questions"]:
        payload = {"duel_id": duel_id, "question_index": question["question_index"], "selected_option_id": "A"}
        answer = client.post("/api/v1/shadow-duel/answer", json=payload, headers=demo).json()
        correct += answer["is_correct"]
    assert code(client.post("/api/v1/shadow-duel/answer", json=payload, headers=demo)) == "DUPLICATE_SUBMISSION"

    result = client.post("/api/v1/shadow-duel/finish", json={"duel_id": duel_id}, headers=demo).json()
    assert result["current_correct_count"] == correct and result["shadow_correct_count"] == 8
    assert result["result"] == ("win" if correct > 8 else "lose" if correct < 8 else "draw")
    assert client.get("/api/v1/auth/me", headers=demo).json()["rating"] == before
    again = client.post("/api/v1/shadow-duel/finish", json={"duel_id": duel_id}, headers=demo)
    assert code(again) == "SESSION_ALREADY_FINISHED"


AI_CALLS = [
    ("diagnose", {}),
    ("mnemonic", {"word": "abandon"}),
    ("quiz", {"target_words": ["abandon"], "style": "wuxia"}),
    ("word-image", {"word": "abandon"}),
]


def test_ai_disabled(client, new_user):
    headers, _ = new_user(rating=1500)
    for path, body in AI_CALLS:
        response = client.post(f"/api/v1/ai/{path}", json=body, headers=headers)
        assert response.status_code == 503 and code(response) == "AI_SERVICE_UNAVAILABLE"


def test_ai_with_fake_services(client, new_user, monkeypatch, tmp_path):
    replies = {
        "diagnose": {"summary": "s", "strengths": ["a"], "weaknesses": [], "recommended_book": "cet4"},
        "mnemonic": {"explanation": "e", "humor_story": "h"},
        "quiz": {"story_passage": "He ___1___ it.", "blanks": [{"index": 1, "expected_word": "abandon", "hint": "放弃"}]},
    }
    current = {}

    def fake_post(url, payload, timeout, headers=None):
        if url.endswith("/txt2img"):
            return {"images": [base64.b64encode(b"png").decode()]}
        return {"choices": [{"message": {"content": "```json\n" + json.dumps(replies[current["name"]]) + "\n```"}}]}

    monkeypatch.setattr(settings, "ai_enabled", True)
    monkeypatch.setattr(ai_service, "_post", fake_post)
    monkeypatch.setattr(ai_service, "IMAGE_DIR", tmp_path)
    headers, _ = new_user(rating=1500)
    for path, body in AI_CALLS:
        current["name"] = path
        response = client.post(f"/api/v1/ai/{path}", json=body, headers=headers)
        assert response.status_code == 200, response.text
        assert response.json()["model_name"]
    assert len(list(tmp_path.iterdir())) == 1

    current["name"] = "mnemonic"
    replies["mnemonic"] = {"wrong": True}
    response = client.post("/api/v1/ai/mnemonic", json={"word": "abandon"}, headers=headers)
    assert code(response) == "AI_SERVICE_UNAVAILABLE"
