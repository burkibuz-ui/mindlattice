import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.config import Settings
from app.database import Base
from app.main import create_app
from app.seed import DEMO_TEACHER

# set TEST_DATABASE_URL to run the suite against PostgreSQL (CI does this)
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")
TEACHER = ("teacher@test.dev", "teacher-pass")


def fresh_database() -> str:
    if not TEST_DATABASE_URL.startswith("sqlite"):
        engine = create_engine(TEST_DATABASE_URL)
        Base.metadata.drop_all(engine)
        engine.dispose()
    return TEST_DATABASE_URL


def make_settings(**overrides) -> Settings:
    values = dict(database_url=fresh_database(), seed_demo_data=False, secret_key="test-secret-" + "x" * 32,
                  teacher_email=TEACHER[0], teacher_password=TEACHER[1])
    values.update(overrides)
    return Settings(**values)


def sign_in(client: TestClient, email: str, password: str) -> dict:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return response.json()["user"]


@pytest.fixture
def anon_client():
    with TestClient(create_app(make_settings())) as test_client:
        yield test_client


@pytest.fixture
def client(anon_client):
    # signed in as a teacher, who can reach every endpoint
    sign_in(anon_client, *TEACHER)
    return anon_client


@pytest.fixture
def demo_client():
    with TestClient(create_app(make_settings(seed_demo_data=True))) as test_client:
        sign_in(test_client, *DEMO_TEACHER)
        yield test_client


@pytest.fixture
def student_id(client) -> int:
    return client.post("/api/students", json={"name": "Test Student"}).json()["id"]
