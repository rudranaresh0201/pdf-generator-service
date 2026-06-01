"""
Pydantic schemas = API contract.

These classes define exactly what JSON shape this service accepts and returns.
Pydantic validates every incoming request automatically.
If a required field is missing or the wrong type, FastAPI returns 422
before your code ever runs.
"""
from pydantic import BaseModel, Field, field_validator
from typing import List
from datetime import date
from enum import Enum


class CurrencyEnum(str, Enum):
    INR = "INR"
    USD = "USD"
    EUR = "EUR"


class LineItem(BaseModel):
    description: str = Field(..., min_length=1, max_length=200)
    quantity: float = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)

    model_config = {
        "json_schema_extra": {
            "example": {
                "description": "Web Development – 40 hrs",
                "quantity": 40,
                "unit_price": 1500.00,
            }
        }
    }

    @property
    def total(self) -> float:
        return round(self.quantity * self.unit_price, 2)


class QuotationRequest(BaseModel):
    """
    The request body for POST /api/v1/generate-pdf.
    This is the contract: the caller MUST provide all required fields
    in exactly this shape.
    """
    quotation_number: str = Field(..., min_length=1)
    client_name: str = Field(..., min_length=1)
    client_email: str | None = Field(None)
    valid_until: date = Field(...)
    currency: CurrencyEnum = Field(default=CurrencyEnum.INR)
    items: List[LineItem] = Field(..., min_length=1)
    notes: str | None = Field(None, max_length=500)

    @field_validator("valid_until")
    @classmethod
    def valid_until_must_be_future(cls, v: date) -> date:
        if v < date.today():
            raise ValueError("valid_until must be today or a future date")
        return v

    @property
    def grand_total(self) -> float:
        return round(sum(item.total for item in self.items), 2)

    model_config = {
        "json_schema_extra": {
            "example": {
                "quotation_number": "QT-2024-001",
                "client_name": "Amplex Technologies Pvt Ltd",
                "client_email": "contact@amplex.in",
                "valid_until": "2024-12-31",
                "currency": "INR",
                "items": [
                    {"description": "Web Development – 40 hrs", "quantity": 40, "unit_price": 1500},
                    {"description": "UI/UX Design", "quantity": 1, "unit_price": 25000},
                ],
                "notes": "Payment due within 30 days of invoice.",
            }
        }
    }
