import uuid

from jose import jwt, JWTError

from app.core.config import settings


def verify_token(token: str) -> uuid.UUID | None:
    """Decode a JWT and return the user_id, or None if invalid/expired.

    Returns None instead of raising because the WebSocket endpoint needs
    to close the connection gracefully on bad auth, not throw an HTTP
    exception (there's no HTTP response to send back once a WebSocket
    handshake is in progress).
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None

    if payload.get("type") != "access":
        return None

    return uuid.UUID(payload["sub"])
