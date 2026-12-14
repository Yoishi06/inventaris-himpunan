"""Database access / CRUD operations."""

from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from .models import Category, Item, Loan, LoanItem, LoanStatus, User
from .schemas import (
    CategoryCreate,
    CategoryUpdate,
    ItemCreate,
    ItemUpdate,
    LoanCreate,
    MemberCreate,
    MemberUpdate,
)


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------
async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_nim(db: AsyncSession, nim: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.nim == nim))
    return result.scalar_one_or_none()


async def get_user_by_identity(db: AsyncSession, identity: str) -> Optional[User]:
    """Look up user by NIM or email (used for login)."""
    result = await db.execute(
        select(User).where((User.nim == identity) | (User.email == identity))
    )
    return result.scalar_one_or_none()


async def create_user(
    db: AsyncSession, user_in: MemberCreate, role: str = "member"
) -> User:
    from .security import hash_password

    db_user = User(
        name=user_in.name,
        nim=user_in.nim,
        email=user_in.email,
        password=hash_password(user_in.password),
        role=role,
        status="Aktif",
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


async def update_user(db: AsyncSession, user: User, user_in: MemberUpdate) -> User:
    from .security import hash_password

    user.name = user_in.name
    user.nim = user_in.nim
    user.email = user_in.email
    if user_in.status:
        user.status = user_in.status
    if user_in.password:
        user.password = hash_password(user_in.password)
    await db.commit()
    await db.refresh(user)
    return user


async def delete_user(db: AsyncSession, user: User) -> None:
    await db.delete(user)
    await db.commit()


async def list_members(db: AsyncSession) -> list[User]:
    result = await db.execute(
        select(User).where(User.role == "member").order_by(User.name)
    )
    return result.scalars().all()


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
async def list_categories(db: AsyncSession) -> list[Category]:
    result = await db.execute(select(Category).order_by(Category.name))
    return result.scalars().all()


async def get_category(db: AsyncSession, category_id: int) -> Optional[Category]:
    result = await db.execute(select(Category).where(Category.id == category_id))
    return result.scalar_one_or_none()


async def create_category(
    db: AsyncSession, category_in: CategoryCreate
) -> Category:
    db_category = Category(**category_in.model_dump())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)
    return db_category


async def update_category(
    db: AsyncSession, category: Category, category_in: CategoryUpdate
) -> Category:
    for field, value in category_in.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    await db.commit()
    await db.refresh(category)
    return category


async def delete_category(db: AsyncSession, category: Category) -> None:
    await db.delete(category)
    await db.commit()


async def category_has_items(db: AsyncSession, category_id: int) -> bool:
    result = await db.execute(
        select(Item).where(Item.category_id == category_id).limit(1)
    )
    return result.scalar_one_or_none() is not None


# ---------------------------------------------------------------------------
# Item
# ---------------------------------------------------------------------------
async def list_items(
    db: AsyncSession,
    search: Optional[str] = None,
    category_id: Optional[int] = None,
) -> list[Item]:
    query = select(Item).options(selectinload(Item.category))
    if search:
        like = f"%{search}%"
        query = query.where(
            (Item.name.ilike(like)) | (Item.code.ilike(like))
        )
    if category_id is not None:
        query = query.where(Item.category_id == category_id)
    query = query.order_by(Item.name)
    result = await db.execute(query)
    return result.scalars().all()


async def get_item(db: AsyncSession, item_id: int) -> Optional[Item]:
    result = await db.execute(
        select(Item).options(selectinload(Item.category)).where(Item.id == item_id)
    )
    return result.scalar_one_or_none()


async def create_item(db: AsyncSession, item_in: ItemCreate) -> Item:
    data = item_in.model_dump()
    db_item = Item(**data)
    db.add(db_item)
    await db.commit()
    await db.refresh(db_item)
    return db_item


async def update_item(db: AsyncSession, item: Item, item_in: ItemUpdate) -> Item:
    for field, value in item_in.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    await db.commit()
    await db.refresh(item)
    return item


async def delete_item(db: AsyncSession, item: Item) -> None:
    await db.delete(item)
    await db.commit()


async def item_has_loans(db: AsyncSession, item_id: int) -> bool:
    """Check if item has been actually borrowed (APPROVED or RETURNED loans).
    PENDING/REJECTED loans don't count as borrowing history.
    """
    from .models import Loan, LoanItem, LoanStatus
    result = await db.execute(
        select(LoanItem)
        .join(Loan, LoanItem.loan_id == Loan.id)
        .where(LoanItem.item_id == item_id)
        .where(Loan.status.in_([LoanStatus.APPROVED, LoanStatus.RETURNED]))
        .limit(1)
    )
    return result.scalar_one_or_none() is not None


# ---------------------------------------------------------------------------
# Loan
# ---------------------------------------------------------------------------
async def list_loans(
    db: AsyncSession, user_id: Optional[int] = None
) -> list[Loan]:
    query = select(Loan)
    if user_id is not None:
        query = query.where(Loan.user_id == user_id)
    query = query.order_by(Loan.id.desc())
    result = await db.execute(query)
    return result.scalars().all()


async def get_loan_for_update(db: AsyncSession, loan_id: int) -> Optional[Loan]:
    """Lock a loan row for update (used in decide / return)."""
    result = await db.execute(
        select(Loan).where(Loan.id == loan_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def get_loan_items(db: AsyncSession, loan_id: int) -> list[LoanItem]:
    result = await db.execute(
        select(LoanItem)
        .options(selectinload(LoanItem.item))
        .where(LoanItem.loan_id == loan_id)
    )
    return result.scalars().all()


async def create_loan(db: AsyncSession, loan_in: LoanCreate, user_id: int) -> Loan:
    now = datetime.now(timezone.utc)
    loan = Loan(
        user_id=user_id,
        code=f"TMP-{now.strftime('%Y%m%d%H%M%S')}",
        loan_date=loan_in.loan_date,
        due_date=loan_in.due_date,
        purpose=loan_in.purpose,
        status="PENDING",
    )
    db.add(loan)
    await db.flush()  # obtain loan.id before commit

    for line in loan_in.items:
        db.add(
            LoanItem(loan_id=loan.id, item_id=line.item_id, quantity=line.quantity)
        )

    await db.commit()
    await db.refresh(loan)
    return loan


async def decide_loan(
    db: AsyncSession, loan: Loan, status_value: str
) -> Loan:
    """Approve or reject a pending loan with row locking + stock check."""
    if loan.status != "PENDING":
        raise ValueError("Pengajuan ini sudah diproses.")

    if status_value == "APPROVED":
        loan_items = await get_loan_items(db, loan.id)
        for li in loan_items:
            locked_item = await db.execute(
                select(Item).where(Item.id == li.item_id).with_for_update()
            )
            item_obj = locked_item.scalar_one()
            if item_obj.quantity < li.quantity:
                raise ValueError(f"Stok {item_obj.name} tidak mencukupi.")
            item_obj.quantity -= li.quantity

    loan.status = status_value
    await db.commit()
    await db.refresh(loan)
    return loan


async def mark_loan_returned(
    db: AsyncSession,
    loan: Loan,
    returned_at: date,
    condition: str,
    notes: Optional[str],
) -> Loan:
    if loan.status != "APPROVED":
        raise ValueError("Hanya peminjaman yang disetujui dapat dikembalikan.")

    loan_items = await get_loan_items(db, loan.id)
    for li in loan_items:
        locked_item = await db.execute(
            select(Item).where(Item.id == li.item_id).with_for_update()
        )
        item_obj = locked_item.scalar_one()
        item_obj.quantity += li.quantity

    loan.status = "RETURNED"
    loan.returned_at = returned_at
    loan.return_condition = condition
    loan.return_notes = notes
    await db.commit()
    await db.refresh(loan)
    return loan
