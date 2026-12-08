"""Authentication routes (login, me, logout)."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..crud import get_user_by_identity
from ..database import get_db
from ..dependencies import get_current_user
from ..models import User
from ..schemas import LoginRequest, LoginResponse, LogoutResponse, MeResponse, UserOut
from ..security import create_access_token, verify_password

settings = get_settings()

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate with NIM/email + password. Returns a JWT bearer token."""
    user = await get_user_by_identity(db, payload.identity)
    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="NIM/ID atau password tidak sesuai.",
        )

    if user.status != "Aktif":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akun tidak aktif.",
        )

    access_token = create_access_token(
        data={"user_id": user.id, "role": user.role},
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )
    return LoginResponse(
        token=access_token,
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=MeResponse)
async def me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return MeResponse(user=UserOut.model_validate(current_user))


@router.post("/logout", response_model=LogoutResponse)
async def logout(current_user: User = Depends(get_current_user)):
    """Logout (client-side token deletion; kept for API parity)."""
    return LogoutResponse(message="Berhasil keluar.")
