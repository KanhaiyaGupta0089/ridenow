from fastapi import Depends, Header
from jose import jwt, JWTError

from ridenow_common.exceptions import UnauthorizedError, ForbiddenError

from app.core.config import settings


def get_current_user(authorization: str = Header(...)) -> dict:
    if not authorization.startswith("Bearer "):
        raise UnauthorizedError("Missing bearer token", error_code="missing_token")

    token = authorization.removeprefix("Bearer ")
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        raise UnauthorizedError("Invalid or expired token", error_code="invalid_token")

    if payload.get("type") != "access":
        raise UnauthorizedError("Not an access token", error_code="wrong_token_type")

    return {"user_id": payload["sub"], "role": payload["role"]}


def require_role(*allowed_roles: str):
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise ForbiddenError("Insufficient permissions", error_code="insufficient_role")
        return user

    return dependency
