# AI 辅助生成，见根目录 README.md
def test_health(client):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok" and body["word_count"] == 12895


def test_auth_errors(client, new_user):
    _, user = new_user()
    taken = client.post("/api/v1/auth/register", json={"username": user["username"], "password": "secret123"})
    assert taken.status_code == 409 and taken.json()["error"]["code"] == "USERNAME_TAKEN"
    wrong = client.post("/api/v1/auth/login", json={"username": user["username"], "password": "nope123"})
    assert wrong.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert client.get("/api/v1/auth/me").json()["error"]["code"] == "UNAUTHORIZED"
    short = client.post("/api/v1/auth/register", json={"username": "ab", "password": "secret123"})
    assert short.status_code == 400 and short.json()["error"]["code"] == "VALIDATION_ERROR"


def test_convert(client):
    body = client.get("/api/v1/vocab/convert?rating=1500").json()
    assert body["direction"] == "rating_to_vocab" and body["rating_range"] is None
    assert client.get("/api/v1/vocab/convert?vocab_size=6000").json()["rating_range"]
    assert client.get("/api/v1/vocab/convert").status_code == 400
    assert client.get("/api/v1/vocab/convert?rating=1&vocab_size=1").status_code == 400


def test_placement_flow(client, new_user):
    headers, _ = new_user()
    start = client.post("/api/v1/placement/start", json={}, headers=headers)
    assert start.status_code == 201
    session_id = start.json()["session_id"]
    early = client.post("/api/v1/placement/finish", json={"session_id": session_id}, headers=headers)
    assert early.status_code == 400

    for index in range(15):
        payload = {"session_id": session_id, "question_index": index, "judgment": "known"}
        response = client.post("/api/v1/placement/answer", json=payload, headers=headers)
        assert response.status_code == 200
        if index == 0:
            repeat = client.post("/api/v1/placement/answer", json=payload, headers=headers)
            assert repeat.json()["error"]["code"] == "DUPLICATE_SUBMISSION"
            resumed = client.post("/api/v1/placement/start", json={}, headers=headers).json()
            assert resumed["session_id"] == session_id and resumed["current_index"] == 1
    assert response.json()["is_completed"] and response.json()["next_question"] is None

    result = client.post("/api/v1/placement/finish", json={"session_id": session_id}, headers=headers).json()
    assert result["known_count"] == 15 and result["final_rating"] > 2200
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert me["is_calibrated"] and me["rating"] == me["max_rating"] == result["final_rating"]
    for path, body in (("finish", {"session_id": session_id}), ("start", {})):
        again = client.post(f"/api/v1/placement/{path}", json=body, headers=headers)
        assert again.json()["error"]["code"] == "SESSION_ALREADY_FINISHED"
