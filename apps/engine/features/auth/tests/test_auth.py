"""Tests for JWT auth verification and role-enforcement dependencies."""

from __future__ import annotations

import time
from uuid import uuid4

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from features.auth.deps import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_ISSUER,
    MAX_TOKEN_TTL_SECONDS,
    AuthUser,
    CurrentUser,
    InstructorUser,
    get_jwt_secret,
    verify_engine_jwt,
)

TEST_SECRET = "test-engine-jwt-secret-must-be-at-least-32-bytes"
USER_ID = str(uuid4())


def _make_token(
    *,
    sub: str = USER_ID,
    email: str = "alice@test.local",
    role: str = "student",
    ttl: int = 60,
    iss: str = JWT_ISSUER,
    aud: str = JWT_AUDIENCE,
    iat: int | None = None,
    extra: dict[str, object] | None = None,
) -> str:
    now = iat if iat is not None else int(time.time())
    payload: dict[str, object] = {
        "sub": sub,
        "email": email,
        "role": role,
        "iss": iss,
        "aud": aud,
        "iat": now,
        "exp": now + ttl,
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, TEST_SECRET, algorithm=JWT_ALGORITHM)


# --- Unit: verify_engine_jwt ---


def test_verify_valid_student_token() -> None:
    token = _make_token()
    user = verify_engine_jwt(token, secret=TEST_SECRET)
    assert isinstance(user, AuthUser)
    assert str(user.id) == USER_ID
    assert user.email == "alice@test.local"
    assert user.role.value == "student"


def test_verify_valid_instructor_token() -> None:
    token = _make_token(role="instructor")
    user = verify_engine_jwt(token, secret=TEST_SECRET)
    assert user.role.value == "instructor"


def test_verify_expired_token_raises_401() -> None:
    token = _make_token(iat=int(time.time()) - 200, ttl=60)
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        verify_engine_jwt(token, secret=TEST_SECRET)
    assert exc_info.value.status_code == 401
    assert exc_info.value.detail["error"]["code"] == "TOKEN_EXPIRED"


def test_verify_bad_signature_raises_401() -> None:
    token = _make_token()
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        verify_engine_jwt(token, secret="wrong-secret-that-is-at-least-32-chars-long!!")
    assert exc_info.value.status_code == 401
    assert exc_info.value.detail["error"]["code"] == "INVALID_TOKEN"


def test_verify_wrong_issuer_raises_401() -> None:
    token = _make_token(iss="wrong-issuer")
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        verify_engine_jwt(token, secret=TEST_SECRET)
    assert exc_info.value.status_code == 401


def test_verify_wrong_audience_raises_401() -> None:
    token = _make_token(aud="wrong-audience")
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        verify_engine_jwt(token, secret=TEST_SECRET)
    assert exc_info.value.status_code == 401


def test_verify_ttl_exceeds_policy_raises_401() -> None:
    token = _make_token(ttl=MAX_TOKEN_TTL_SECONDS + 100)
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        verify_engine_jwt(token, secret=TEST_SECRET)
    assert exc_info.value.status_code == 401
    assert exc_info.value.detail["error"]["code"] == "INVALID_TOKEN"


def test_verify_invalid_role_raises_401() -> None:
    token = _make_token(role="admin")
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        verify_engine_jwt(token, secret=TEST_SECRET)
    assert exc_info.value.status_code == 401


def test_get_jwt_secret_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ENGINE_JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="ENGINE_JWT_SECRET"):
        get_jwt_secret()


def test_get_jwt_secret_too_short_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENGINE_JWT_SECRET", "tooshort")
    with pytest.raises(RuntimeError, match="ENGINE_JWT_SECRET"):
        get_jwt_secret()


# --- Integration: FastAPI dependency injection via TestClient ---


def _build_test_app() -> FastAPI:
    test_app = FastAPI()

    @test_app.get("/protected")
    async def protected(user: CurrentUser) -> dict[str, str]:
        return {"userId": str(user.id), "role": user.role.value}

    @test_app.get("/instructor-only")
    async def instructor_only(
        user: InstructorUser,
    ) -> dict[str, str]:
        return {"userId": str(user.id)}

    return test_app


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    monkeypatch.setenv("ENGINE_JWT_SECRET", TEST_SECRET)
    return _build_test_app()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def test_protected_no_token_returns_401(client: TestClient) -> None:
    resp = client.get("/protected")
    assert resp.status_code == 401


def test_protected_valid_token_returns_200(client: TestClient) -> None:
    token = _make_token()
    resp = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["userId"] == USER_ID
    assert body["role"] == "student"


def test_protected_expired_token_returns_401(client: TestClient) -> None:
    token = _make_token(iat=int(time.time()) - 200, ttl=60)
    resp = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_instructor_only_student_returns_403(client: TestClient) -> None:
    token = _make_token(role="student")
    resp = client.get("/instructor-only", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
    assert resp.json()["detail"]["error"]["code"] == "FORBIDDEN"


def test_instructor_only_instructor_returns_200(client: TestClient) -> None:
    token = _make_token(role="instructor")
    resp = client.get("/instructor-only", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200


def test_malformed_bearer_returns_401(client: TestClient) -> None:
    resp = client.get("/protected", headers={"Authorization": "Bearer "})
    assert resp.status_code == 401


def test_non_bearer_scheme_returns_401(client: TestClient) -> None:
    resp = client.get("/protected", headers={"Authorization": "Basic dXNlcjpwYXNz"})
    assert resp.status_code == 401
