"""Loan routes."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..crud import (
    create_loan,
    decide_loan,
    get_loan_for_update,
    get_loan_items,
    list_loans,
    mark_loan_returned,
)
from ..database import get_db
from ..dependencies import get_current_user, require_admin
from ..models import Item, Loan, LoanItem, User
from ..schemas import (
    ItemOut,
    LoanCreate,
    LoanDecision,
    LoanItemOut,
    LoanListOut,
    LoanOut,
    LoanReturn,
    ListResponse,
    UserOut,
)

router = APIRouter(prefix="/loans", tags=["loans"])


def _loan_to_out(loan: Loan, loan_items: list[LoanItem]) -> LoanOut:
    """Convert ORM loan + items into the Pydantic output shape."""
    item_outs = []
    for li in loan_items:
        item_outs.append(
            LoanItemOut(
                item_id=li.item_id,
                quantity=li.quantity,
                item=ItemOut.model_validate(li.item),
            )
        )
    return LoanOut(
        id=loan.id,
        code=loan.code,
        member_id=loan.user_id,
        loan_date=loan.loan_date,
        due_date=loan.due_date,
        purpose=loan.purpose,
        status=loan.status,
        returned_at=loan.returned_at,
        return_condition=loan.return_condition,
        return_notes=loan.return_notes,
        member=None,
        details=item_outs,
    )


def _loan_to_list_out(loan: Loan, loan_items: list[LoanItem], user: Optional[User] = None) -> LoanListOut:
    item_outs = []
    for li in loan_items:
        item_outs.append(
            LoanItemOut(
                item_id=li.item_id,
                quantity=li.quantity,
                item=ItemOut.model_validate(li.item),
            )
        )
    return LoanListOut(
        id=loan.id,
        code=loan.code,
        member_id=loan.user_id,
        loan_date=loan.loan_date,
        due_date=loan.due_date,
        purpose=loan.purpose,
        status=loan.status,
        returned_at=loan.returned_at,
        member=UserOut.model_validate(user) if user else None,
        details=item_outs,
    )


@router.get("", response_model=ListResponse)
async def list_loans_endpoint(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Members see their own loans; admins see all."""
    user_id = None if current_user.role == "admin" else current_user.id
    loans = await list_loans(db, user_id=user_id)

    result = await db.execute(select(User))
    users = {u.id: u for u in result.scalars().all()}

    # Fetch loan items for each loan
    loan_items_map = {}
    for loan in loans:
        items = await get_loan_items(db, loan.id)
        loan_items_map[loan.id] = items

    return ListResponse(
        data=[_loan_to_list_out(l, loan_items_map.get(l.id, []), users.get(l.user_id)) for l in loans]
    )


@router.post("", response_model=LoanOut, status_code=status.HTTP_201_CREATED)
async def create_loan_endpoint(
    payload: LoanCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    loan = await create_loan(db, payload, user_id=current_user.id)

    # Finalize loan code: PJ-<id padded>
    loan.code = f"PJ-{str(loan.id).zfill(3)}"
    await db.commit()
    await db.refresh(loan)

    items = await get_loan_items(db, loan.id)
    return _loan_to_out(loan, items)


@router.get("/{loan_id}", response_model=LoanOut)
async def get_loan_endpoint(
    loan_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Loan).where(Loan.id == loan_id))
    loan = result.scalar_one_or_none()
    if not loan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Peminjaman tidak ditemukan."
        )

    if current_user.role != "admin" and loan.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Akses ditolak.")

    items = await get_loan_items(db, loan_id)
    for li in items:
        item_result = await db.execute(select(Item).where(Item.id == li.item_id))
        li.item = item_result.scalar_one()

    return _loan_to_out(loan, items)


@router.patch("/{loan_id}/decision", response_model=LoanOut)
async def decide_loan_endpoint(
    loan_id: int,
    payload: LoanDecision,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    status_value = payload.status
    if status_value not in ("APPROVED", "REJECTED"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Status harus APPROVED atau REJECTED.",
        )

    loan = await get_loan_for_update(db, loan_id)
    if not loan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Peminjaman tidak ditemukan."
        )

    try:
        loan = await decide_loan(db, loan, status_value)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )

    items = await get_loan_items(db, loan_id)
    for li in items:
        item_result = await db.execute(select(Item).where(Item.id == li.item_id))
        li.item = item_result.scalar_one()

    return _loan_to_out(loan, items)


@router.post("/{loan_id}/return", response_model=LoanOut)
async def return_loan_endpoint(
    loan_id: int,
    payload: LoanReturn,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    loan = await get_loan_for_update(db, loan_id)
    if not loan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Peminjaman tidak ditemukan."
        )

    try:
        loan = await mark_loan_returned(
            db, loan, payload.returned_at, payload.condition, payload.notes
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )

    items = await get_loan_items(db, loan_id)
    for li in items:
        item_result = await db.execute(select(Item).where(Item.id == li.item_id))
        li.item = item_result.scalar_one()

    return _loan_to_out(loan, items)
