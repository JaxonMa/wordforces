# AI 辅助生成，见根目录 README.md
import os
import tempfile
from pathlib import Path

# 必须在导入应用前指向临时数据库
_tmp = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}"
os.environ["JWT_SECRET"] = "test-secret-key-with-enough-length-0123456789"
os.environ["AI_ENABLED"] = "false"

import itertools

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.orm import User

_names = itertools.count()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def new_user(client):
    """注册用户；传 rating 则直接置为已定级。"""

    def make(rating: int | None = None):
        response = client.post(
            "/api/v1/auth/register", json={"username": f"user{next(_names)}", "password": "secret123"}
        )
        body = response.json()
        headers = {"Authorization": f"Bearer {body['access_token']}"}
        if rating is not None:
            with SessionLocal() as db:
                user = db.get(User, body["user"]["id"])
                user.rating = user.max_rating = rating
                user.is_calibrated = True
                db.commit()
        return headers, body["user"]

    return make
