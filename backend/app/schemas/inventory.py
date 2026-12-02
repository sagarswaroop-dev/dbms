from __future__ import annotations

import re
from pydantic import BaseModel, Field, field_validator


EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-()\s]{5,20}$")


class SupplierCreate(BaseModel):
    supplier_name: str = Field(..., min_length=1, max_length=100)
    contact_email: str = Field(..., min_length=3, max_length=100)
    phone_number: str | None = Field(default=None, max_length=20)

    @field_validator("supplier_name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Supplier name is required.")
        return trimmed

    @field_validator("contact_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        trimmed = value.strip()
        if not EMAIL_REGEX.match(trimmed):
            raise ValueError("Please enter a valid contact email address.")
        return trimmed

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        if not trimmed:
            return None
        if not PHONE_REGEX.match(trimmed):
            raise ValueError("Phone number must be 5-20 characters (digits, +, -, spaces, parentheses).")
        return trimmed


class SupplierOut(BaseModel):
    supplier_id: int
    supplier_name: str
    contact_email: str
    phone_number: str | None
    product_count: int = 0


class ProductCreate(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=100)
    quantity_in_stock: int = Field(..., ge=0, description="Initial stock quantity (>= 0)")
    reorder_level: int = Field(default=10, ge=0, description="Reorder threshold level (>= 0)")
    supplier_id: int = Field(..., gt=0, description="Existing Supplier ID")

    @field_validator("product_name")
    @classmethod
    def validate_product_name(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Product name is required.")
        return trimmed


class ProductOut(BaseModel):
    product_id: int
    product_name: str
    quantity_in_stock: int
    reorder_level: int
    supplier_id: int | None
    supplier_name: str
    is_low_stock: bool


class StockUpdateRequest(BaseModel):
    quantity_change: int = Field(
        ...,
        description="Positive integer to add stock, negative integer to deduct/sell stock.",
    )

    @field_validator("quantity_change")
    @classmethod
    def validate_non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Quantity change must be non-zero (e.g., +10 or -5).")
        return value


class NotificationOut(BaseModel):
    notification_id: int
    product_id: int | None
    product_name: str | None
    current_stock: int | None
    reorder_level: int | None
    created_at: str
    status: str


class StockUpdateResponse(BaseModel):
    status_message: str
    product: ProductOut
    pending_notifications: list[NotificationOut]


class NotificationsListResponse(BaseModel):
    pending: list[NotificationOut]
    acknowledged: list[NotificationOut]
    pending_count: int


class AcknowledgeResponse(BaseModel):
    acknowledged_count: int
    message: str


class HealthResponse(BaseModel):
    status: str
    engine: str
    trigger_active: bool
    suppliers_count: int
    products_count: int
    low_stock_count: int
    pending_notifications_count: int
