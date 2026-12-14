"""Pydantic v2 schemas for request/response validation and serialization.

All models use camelCase aliases to match the frontend/API contract
(e.g. `loan_date` ↔ `loanDate`, `item_id` ↔ `itemId`).
"""

from datetime import date
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


def to_camel(string: str) -> str:
    """Convert snake_case to camelCase."""
    parts = string.split("_")
    return parts[0] + "".join(p.title() for p in parts[1:])

# ---------------------------------------------------------------------------
# Base config shared by all schemas
# ---------------------------------------------------------------------------
_API_MODEL_CONFIG = ConfigDict(
    from_attributes=True,
    populate_by_name=True,
    alias_generator=to_camel,
)

_REQUEST_MODEL_CONFIG = ConfigDict(
    populate_by_name=True,
    alias_generator=to_camel,
)


# ---------------------------------------------------------------------------
# Token / Auth
# ---------------------------------------------------------------------------
class Token(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


class LoginRequest(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    identity: str = Field(..., description="NIM or admin username/email")
    password: str


class UserOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    id: int
    nim: Optional[str] = None
    name: str
    email: str
    role: str
    status: str


class LoginResponse(BaseModel):
    model_config = _API_MODEL_CONFIG

    token: str
    user: UserOut


class MeResponse(BaseModel):
    model_config = _API_MODEL_CONFIG

    user: UserOut


class LogoutResponse(BaseModel):
    model_config = _API_MODEL_CONFIG

    message: str


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
class CategoryBase(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    name: str = Field(..., max_length=255)
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(CategoryBase):
    pass


class CategoryOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    id: int
    name: str
    description: Optional[str] = None


# ---------------------------------------------------------------------------
# Item
# ---------------------------------------------------------------------------
class ItemBase(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    category_id: int
    code: str = Field(..., max_length=64)
    name: str = Field(..., max_length=255)
    quantity: int = Field(0, ge=0)
    condition: str = Field("Baik")
    location: str = Field("Ruang Inventaris", max_length=255)
    description: Optional[str] = None
    emoji: Optional[str] = Field("📦", max_length=20)


class ItemCreate(ItemBase):
    pass


class ItemUpdate(ItemBase):
    pass


class ItemOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    id: int
    code: str
    name: str
    category_id: int
    quantity: int
    condition: str
    location: str
    description: Optional[str] = None
    emoji: str


# ---------------------------------------------------------------------------
# Loan
# ---------------------------------------------------------------------------
class LoanItemIn(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    item_id: int
    quantity: int = Field(..., ge=1)


class LoanCreate(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    loan_date: date
    due_date: date
    purpose: str = Field(..., max_length=2000)
    items: List[LoanItemIn] = Field(..., min_length=1)


class LoanItemOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    item_id: int
    quantity: int
    item: ItemOut


class LoanDecision(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    status: str = Field(..., description="APPROVED atau REJECTED")


class LoanReturn(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    returned_at: date
    condition: str
    notes: Optional[str] = None


class LoanOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    id: int
    code: str
    member_id: int
    loan_date: Optional[date] = None
    due_date: Optional[date] = None
    purpose: str
    status: str
    returned_at: Optional[date] = None
    return_condition: Optional[str] = None
    return_notes: Optional[str] = None

    member: Optional[UserOut] = None
    details: List[LoanItemOut] = []


class LoanListOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    id: int
    code: str
    member_id: int
    loan_date: Optional[date] = None
    due_date: Optional[date] = None
    purpose: str
    status: str
    returned_at: Optional[date] = None

    member: Optional[UserOut] = None
    details: List[LoanItemOut] = []


# ---------------------------------------------------------------------------
# Member (User management)
# ---------------------------------------------------------------------------
class MemberCreate(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    name: str = Field(..., max_length=255)
    nim: str = Field(..., max_length=32)
    email: EmailStr = Field(..., max_length=255)
    password: str = Field(..., min_length=8)


class MemberUpdate(BaseModel):
    model_config = _REQUEST_MODEL_CONFIG

    name: str = Field(..., max_length=255)
    nim: str = Field(..., max_length=32)
    email: EmailStr = Field(..., max_length=255)
    status: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)


class MemberOut(BaseModel):
    model_config = _API_MODEL_CONFIG

    id: int
    name: str
    nim: str
    email: str
    status: str


# ---------------------------------------------------------------------------
# Wrappers (match Laravel response shape)
# ---------------------------------------------------------------------------
class ListResponse(BaseModel):
    model_config = _API_MODEL_CONFIG

    data: list


class DetailResponse(BaseModel):
    model_config = _API_MODEL_CONFIG

    data: object
