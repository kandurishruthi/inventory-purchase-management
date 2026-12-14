from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, EmailStr
from typing import Literal, Optional
from .config import settings

class LoginIn(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=12)
    role: Literal["admin", "user"] = "user"

class UserOut(BaseModel):
    id: int
    username: str
    role: Literal["admin", "user"]
    model_config = ConfigDict(from_attributes=True)

class SupplierIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class SupplierOut(SupplierIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ProductIn(BaseModel):
    sku: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=180)
    category: str = settings.default_product_category
    description: Optional[str] = None
    unit_price: float = Field(default=settings.default_product_unit_price, ge=0)
    quantity: int = Field(default=settings.default_product_quantity, ge=0)
    reorder_level: int = Field(default=settings.default_product_reorder_level, ge=0)
    supplier_id: Optional[int] = None
    is_active: bool = settings.default_product_is_active

class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(default=None, min_length=1, max_length=60)
    name: Optional[str] = Field(default=None, min_length=1, max_length=180)
    category: Optional[str] = None
    description: Optional[str] = None
    unit_price: Optional[float] = Field(default=None, ge=0)
    reorder_level: Optional[int] = Field(default=None, ge=0)
    supplier_id: Optional[int] = None
    is_active: Optional[bool] = None

class ProductOut(ProductIn):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class StockMovementIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    reference: Optional[str] = None
    notes: Optional[str] = None
    supplier_id: Optional[int] = None

class TransactionOut(BaseModel):
    id: int
    product_id: int
    transaction_type: str
    quantity: int
    stock_before: int
    stock_after: int
    reference: Optional[str]
    notes: Optional[str]
    supplier_id: Optional[int]
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
