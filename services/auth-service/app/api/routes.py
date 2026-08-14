from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from ridenow_common.exceptions import ConflictError, UnauthorizedError, ForbiddenError

from app.core.database import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.repository.user_repository import get_user_by_email, create_user
from app.schemas.user import SignupRequest, LoginRequest, TokenResponse, UserResponse

router = APIRouter()


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, db: AsyncSession = Depends(get_db)):
    if await get_user_by_email(db, payload.email):
        raise ConflictError("Email already registered", error_code="email_taken")

    user = await create_user(
        db,
        email=payload.email,
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    return user


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid credentials", error_code="invalid_credentials")
    if not user.is_active:
        raise ForbiddenError("Account disabled", error_code="account_disabled")

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id), user.role),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(refresh_token: str):
    try:
        payload = decode_token(refresh_token)
    except Exception:
        raise UnauthorizedError("Invalid refresh token", error_code="invalid_refresh_token")

    if payload.get("type") != "refresh":
        raise UnauthorizedError("Not a refresh token", error_code="invalid_token_type")

    return TokenResponse(
        access_token=create_access_token(payload["sub"], payload["role"]),
        refresh_token=create_refresh_token(payload["sub"], payload["role"]),
    )


@router.get("/verify")
def verify(token: str):
    """Internal endpoint the api-gateway calls to validate a token (or gateway can decode locally)."""
    try:
        payload = decode_token(token)
    except Exception:
        raise UnauthorizedError("Invalid token", error_code="invalid_token")
    return {"user_id": payload["sub"], "role": payload["role"]}
