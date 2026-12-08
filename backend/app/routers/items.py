"""Item routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import (
    create_item,
    delete_item,
    get_item,
    item_has_loans,
    list_items,
    update_item,
)
from ..database import get_db
from ..dependencies import require_admin, require_member_or_admin
from ..models import User
from ..schemas import ItemCreate, ItemOut, ItemUpdate, ListResponse

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=ListResponse)
async def list_items_endpoint(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_member_or_admin),
):
    items = await list_items(db, search=search, category_id=category_id)
    return ListResponse(data=[ItemOut.model_validate(i) for i in items])


@router.get("/{item_id}", response_model=ItemOut)
async def get_item_endpoint(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_member_or_admin),
):
    item = await get_item(db, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Barang tidak ditemukan."
        )
    return item


@router.post("", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
async def create_item_endpoint(
    payload: ItemCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_admin),
):
    return await create_item(db, payload)


@router.put("/{item_id}", response_model=ItemOut)
async def update_item_endpoint(
    item_id: int,
    payload: ItemUpdate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_admin),
):
    item = await get_item(db, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Barang tidak ditemukan."
        )
    return await update_item(db, item, payload)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item_endpoint(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_admin),
):
    item = await get_item(db, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Barang tidak ditemukan."
        )
    if await item_has_loans(db, item_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Barang memiliki riwayat peminjaman dan tidak dapat dihapus.",
        )
    await delete_item(db, item)
    return None
