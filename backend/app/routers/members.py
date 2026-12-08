"""Member (user) management routes - admin only."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..crud import (
    create_user,
    delete_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_nim,
    list_members,
    update_user,
)
from ..database import get_db
from ..dependencies import require_admin
from ..models import Loan, User
from ..schemas import ListResponse, MemberCreate, MemberOut, MemberUpdate

router = APIRouter(prefix="/members", tags=["members"])


@router.get("", response_model=ListResponse)
async def list_members_endpoint(
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    members = await list_members(db)
    return ListResponse(data=[MemberOut.model_validate(m) for m in members])


@router.post(
    "", response_model=MemberOut, status_code=status.HTTP_201_CREATED
)
async def create_member_endpoint(
    payload: MemberCreate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if await get_user_by_nim(db, payload.nim):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="NIM sudah terdaftar."
        )
    if await get_user_by_email(db, payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email sudah terdaftar."
        )
    user = await create_user(db, payload, role="member")
    return user


@router.put("/{member_id}", response_model=MemberOut)
async def update_member_endpoint(
    member_id: int,
    payload: MemberUpdate,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    member = await get_user_by_id(db, member_id)
    if not member or member.role != "member":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Anggota tidak ditemukan."
        )

    if payload.status == "Nonaktif" and member.id == _admin.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tidak dapat menonaktifkan akun sendiri.",
        )

    existing_nim = await get_user_by_nim(db, payload.nim)
    if existing_nim and existing_nim.id != member_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="NIM sudah terdaftar."
        )
    existing_email = await get_user_by_email(db, payload.email)
    if existing_email and existing_email.id != member_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email sudah terdaftar."
        )

    user = await update_user(db, member, payload)
    return user


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member_endpoint(
    member_id: int,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    member = await get_user_by_id(db, member_id)
    if not member or member.role != "member":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Anggota tidak ditemukan."
        )

    result = await db.execute(
        select(Loan).where(Loan.user_id == member_id).limit(1)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Anggota memiliki riwayat peminjaman dan tidak dapat dihapus.",
        )

    await delete_user(db, member)
    return None
