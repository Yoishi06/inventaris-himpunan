"""Category routes."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import (
    category_has_items,
    create_category,
    delete_category,
    get_category,
    list_categories,
    update_category,
)
from ..database import get_db
from ..dependencies import require_admin, require_member_or_admin
from ..models import User
from ..schemas import CategoryCreate, CategoryOut, CategoryUpdate, ListResponse

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=ListResponse)
async def list_categories_endpoint(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_member_or_admin),
):
    items = await list_categories(db)
    return ListResponse(data=[CategoryOut.model_validate(i) for i in items])


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
async def create_category_endpoint(
    payload: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_admin),
):
    existing = await get_category_by_name(db, payload.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Nama kategori sudah digunakan.",
        )
    return await create_category(db, payload)


@router.put("/{category_id}", response_model=CategoryOut)
async def update_category_endpoint(
    category_id: int,
    payload: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_admin),
):
    category = await get_category(db, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Kategori tidak ditemukan."
        )
    return await update_category(db, category, payload)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category_endpoint(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_admin),
):
    category = await get_category(db, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Kategori tidak ditemukan."
        )
    if await category_has_items(db, category_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Kategori masih digunakan oleh inventaris.",
        )
    await delete_category(db, category)
    return None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
async def get_category_by_name(db, name: str):
    from sqlalchemy import select
    from ..models import Category

    result = await db.execute(select(Category).where(Category.name == name))
    return result.scalar_one_or_none()
