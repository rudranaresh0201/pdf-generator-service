"""
Tests for schema validation — verifying our API contract is enforced.
These tests don't touch HTTP at all, just pure Python.
"""
import pytest
from datetime import date, timedelta
from pydantic import ValidationError
from app.schemas.quotation import QuotationRequest, LineItem


def future_date(days=30) -> date:
    return date.today() + timedelta(days=days)


def valid_payload(**overrides) -> dict:
    base = {
        "quotation_number": "QT-2024-001",
        "client_name": "Amplex Technologies",
        "valid_until": future_date().isoformat(),
        "currency": "INR",
        "items": [{"description": "Development", "quantity": 10, "unit_price": 1000}],
    }
    base.update(overrides)
    return base


def test_valid_quotation_passes():
    q = QuotationRequest(**valid_payload())
    assert q.quotation_number == "QT-2024-001"
    assert q.grand_total == 10000.0


def test_grand_total_calculated_correctly():
    q = QuotationRequest(**valid_payload(items=[
        {"description": "A", "quantity": 2, "unit_price": 500},
        {"description": "B", "quantity": 3, "unit_price": 200},
    ]))
    assert q.grand_total == 1600.0


def test_missing_client_name_raises():
    payload = valid_payload()
    del payload["client_name"]
    with pytest.raises(ValidationError):
        QuotationRequest(**payload)


def test_empty_items_raises():
    with pytest.raises(ValidationError):
        QuotationRequest(**valid_payload(items=[]))


def test_past_valid_until_raises():
    with pytest.raises(ValidationError):
        QuotationRequest(**valid_payload(valid_until="2020-01-01"))


def test_negative_quantity_raises():
    with pytest.raises(ValidationError):
        QuotationRequest(**valid_payload(items=[
            {"description": "X", "quantity": -5, "unit_price": 100}
        ]))
