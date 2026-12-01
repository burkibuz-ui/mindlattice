from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import User
from app.services.auth import create_token, decode_token, hash_password, verify_password

from .conftest import TEACHER, make_settings, sign_in

NEW_STUDENT = {"name": "Ada", "email": "Ada@Example.com", "password": "correct-horse"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**NEW_STUDENT, **overrides})


def test_password_hash_round_trip():
    stored = hash_password("s3cret-pass")
    assert stored.startswith("scrypt$")
    assert "s3cret-pass" not in stored
    assert verify_password("s3cret-pass", stored)
    assert not verify_password("wrong", stored)
    assert hash_password("s3cret-pass") != stored  # random salt
    assert not verify_password("x", "garbage")


def test_token_round_trip_and_expiry():
    user = User(id=7, email="a@b.c", password_hash="", role="student")
    key, other_key = "k" * 32, "o" * 32
    assert decode_token(create_token(user, key, 10), key) == 7
    with pytest.raises(jwt.InvalidSignatureError):
        decode_token(create_token(user, key, 10), other_key)
    old = datetime.now(timezone.utc) - timedelta(hours=2)
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_token(create_token(user, key, 10, now=old), key)


def test_endpoints_need_a_token(anon_client):
    assert anon_client.get("/api/students").status_code == 401
    assert anon_client.get("/api/teacher/overview").status_code == 401
    anon_client.headers["Authorization"] = "Bearer not-a-token"
    assert anon_client.get("/api/students").status_code == 401


def test_content_is_public(anon_client):
    assert anon_client.get("/api/health").status_code == 200
    assert anon_client.get("/api/problems").status_code == 200


def test_register_creates_a_student_account(anon_client):
    response = register(anon_client)
    assert response.status_code == 201
    user = response.json()["user"]
    assert user["email"] == "ada@example.com"  # normalised
    assert user["role"] == "student"
    assert user["name"] == "Ada"

    anon_client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    assert anon_client.get("/api/auth/me").json()["student_id"] == user["student_id"]
    assert anon_client.get(f"/api/students/{user['student_id']}/mastery").status_code == 200


def test_register_rejects_duplicates_and_short_passwords(anon_client):
    assert register(anon_client).status_code == 201
    assert register(anon_client, email="ada@example.com").status_code == 409
    assert register(anon_client, email="bob@example.com", password="short").status_code == 422
    assert register(anon_client, email="not-an-email").status_code == 422


def test_login(anon_client):
    register(anon_client)
    ok = anon_client.post("/api/auth/login", json={"email": "ADA@example.com", "password": "correct-horse"})
    assert ok.status_code == 200
    bad = anon_client.post("/api/auth/login", json={"email": "ada@example.com", "password": "nope-nope"})
    assert bad.status_code == 401
    unknown = anon_client.post("/api/auth/login", json={"email": "who@example.com", "password": "nope-nope"})
    assert unknown.status_code == 401


def test_students_only_see_their_own_data(anon_client):
    other = register(anon_client, email="bob@example.com", name="Bob").json()["user"]["student_id"]
    me = register(anon_client).json()["user"]["student_id"]
    sign_in(anon_client, "ada@example.com", "correct-horse")

    assert anon_client.get(f"/api/students/{me}/reviews").status_code == 200
    assert anon_client.get(f"/api/students/{other}/reviews").status_code == 403
    assert anon_client.post(f"/api/students/{other}/attempts",
                            json={"problem_id": "sum-1-to-5", "code": "print(15)"}).status_code == 403
    assert anon_client.get("/api/students").status_code == 403
    assert anon_client.get("/api/teacher/overview").status_code == 403


def test_teacher_can_create_student_with_login(client):
    response = client.post("/api/students", json={"name": "Cem", "email": "cem@example.com",
                                                   "password": "cem-password"})
    assert response.status_code == 201
    student = sign_in(client, "cem@example.com", "cem-password")
    assert student["student_id"] == response.json()["id"]


def test_email_and_password_go_together(client):
    assert client.post("/api/students", json={"name": "X", "email": "x@example.com"}).status_code == 422


def test_registration_can_be_closed():
    with TestClient(create_app(make_settings(allow_registration=False))) as c:
        assert register(c).status_code == 403
        sign_in(c, *TEACHER)  # the env teacher still exists


def test_demo_accounts_are_created(demo_client):
    student = sign_in(demo_client, "student-a@mindlattice.demo", "demo-student")
    assert student["name"] == "Student A"
