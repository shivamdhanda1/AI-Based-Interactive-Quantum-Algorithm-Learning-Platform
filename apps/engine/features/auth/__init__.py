"""Auth feature package — JWT verification and role dependencies."""

from features.auth.deps import (
    AuthUser,
    CurrentUser,
    ErrorDetail,
    ErrorEnvelope,
    InstructorUser,
    get_current_user,
    get_jwt_secret,
    require_role,
    verify_engine_jwt,
)

__all__ = [
    "AuthUser",
    "CurrentUser",
    "ErrorDetail",
    "ErrorEnvelope",
    "InstructorUser",
    "get_current_user",
    "get_jwt_secret",
    "require_role",
    "verify_engine_jwt",
]
