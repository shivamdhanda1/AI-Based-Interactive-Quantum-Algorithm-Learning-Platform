"""FastAPI JWT authentication and role-enforcement dependencies."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Annotated, NoReturn
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, ValidationError

from db import Role

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "quantum-web"
JWT_AUDIENCE = "quantum-engine"
MAX_TOKEN_TTL_SECONDS = 300
MIN_SECRET_LENGTH = 32

_bearer_scheme = HTTPBearer(auto_error=False)


class ErrorDetail(BaseModel):
    """Typed error body matching SCHEMA.md §3."""

    code: str
    message: str
    details: dict[str, object] = Field(default_factory=dict)


class ErrorEnvelope(BaseModel):
    """Top-level API error wrapper."""

    error: ErrorDetail


class AuthUser(BaseModel):
    """Authenticated principal extracted from a verified short-lived JWT."""

    id: UUID
    email: str = Field(min_length=1)
    role: Role
    exp: int


def get_jwt_secret() -> str:
    """Read ENGINE_JWT_SECRET from the environment without hardcoded defaults."""
    secret = os.getenv("ENGINE_JWT_SECRET")
    if not secret or len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(
            f"ENGINE_JWT_SECRET environment variable must be set and at least {MIN_SECRET_LENGTH} characters"
        )
    return secret


def _raise_auth_error(
    status_code: int,
    code: str,
    message: str,
    details: dict[str, object] | None = None,
) -> NoReturn:
    envelope = ErrorEnvelope(
        error=ErrorDetail(code=code, message=message, details=details or {})
    )
    headers = {"WWW-Authenticate": "Bearer"} if status_code == status.HTTP_401_UNAUTHORIZED else None
    raise HTTPException(
        status_code=status_code,
        detail=envelope.model_dump(),
        headers=headers,
    )


def verify_engine_jwt(token: str, secret: str | None = None) -> AuthUser:
    """Decode and validate a short-lived Web-to-Engine HS256 JWT."""
    signing_secret = secret if secret is not None else get_jwt_secret()
    try:
        payload = jwt.decode(
            token,
            signing_secret,
            algorithms=[JWT_ALGORITHM],
            audience=JWT_AUDIENCE,
            issuer=JWT_ISSUER,
            options={"require": ["exp", "iat", "sub", "email", "role", "iss", "aud"]},
        )
    except jwt.ExpiredSignatureError:
        _raise_auth_error(status.HTTP_401_UNAUTHORIZED, "TOKEN_EXPIRED", "Authentication token has expired")
    except jwt.InvalidTokenError as exc:
        _raise_auth_error(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_TOKEN",
            "Invalid authentication token",
            {"reason": type(exc).__name__},
        )

    iat = payload.get("iat")
    exp = payload.get("exp")
    if not isinstance(iat, (int, float)) or not isinstance(exp, (int, float)):
        _raise_auth_error(status.HTTP_401_UNAUTHORIZED, "INVALID_TOKEN", "Invalid token timestamps")

    ttl = exp - iat
    if ttl <= 0 or ttl > MAX_TOKEN_TTL_SECONDS:
        _raise_auth_error(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_TOKEN",
            "Token lifetime exceeds short-lived policy",
            {"maxTtlSeconds": MAX_TOKEN_TTL_SECONDS},
        )

    try:
        return AuthUser(
            id=UUID(str(payload["sub"])),
            email=str(payload["email"]),
            role=Role(str(payload["role"])),
            exp=int(exp),
        )
    except (ValidationError, ValueError, KeyError):
        _raise_auth_error(status.HTTP_401_UNAUTHORIZED, "INVALID_TOKEN", "Invalid token claims")


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> AuthUser:
    """FastAPI dependency that enforces Bearer JWT auth and returns the AuthUser."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials.strip():
        _raise_auth_error(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHORIZED",
            "Missing or malformed Bearer token",
        )
    return verify_engine_jwt(credentials.credentials)


def require_role(*allowed_roles: Role) -> Callable[[AuthUser], AuthUser]:
    """FastAPI dependency factory enforcing that the authenticated user has an allowed role."""

    def _check_role(user: Annotated[AuthUser, Depends(get_current_user)]) -> AuthUser:
        if user.role not in allowed_roles:
            _raise_auth_error(
                status.HTTP_403_FORBIDDEN,
                "FORBIDDEN",
                "Insufficient permissions for this resource",
                {"requiredRoles": [role.value for role in allowed_roles]},
            )
        return user

    return _check_role


CurrentUser = Annotated[AuthUser, Depends(get_current_user)]
InstructorUser = Annotated[AuthUser, Depends(require_role(Role.instructor))]
