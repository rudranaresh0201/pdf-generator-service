"""
Tests for the /validate endpoint (no PDF engine needed).
"""
import pytest
from datetime import date, timedelta
from httpx import AsyncClient, ASGITransport
from app.main import app


def future_date(days=30) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


VALID_BODY = {
    "quotation_number": "QT-TEST-001",
    "client_name": "Test Client",
    "valid_until": future_date(),
    "currency": "INR",
    "items": [
        {"description": "Backend Development", "quantity": 20, "unit_price": 2000},
    ],
}


@pytest.mark.asyncio
async def test_validate_returns_200():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/validate", json=VALID_BODY)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["grand_total"] == 40000.0


@pytest.mark.asyncio
async def test_validate_rejects_invalid_body():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/validate", json={"quotation_number": "X"})
    assert response.status_code == 422
