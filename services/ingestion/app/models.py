"""Validation of inbound Lightspeed payloads and mapping to Avro contract records."""
import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

NAMESPACE = uuid.UUID("6f1f4f5e-5a53-4a3e-9f0e-2b6c0b9a7d11")


def cents(amount: float) -> int:
    return round(amount * 100)


def event_id(kind: str, source_id: int, updated_at: datetime) -> str:
    """Same source record + version always yields the same id (idempotency key)."""
    return str(uuid.uuid5(NAMESPACE, f"lightspeed:{kind}:{source_id}:{updated_at.isoformat()}"))


class Line(BaseModel):
    id: int
    product_id: int
    name: str
    quantity: int = Field(gt=0)
    unit_price: float = Field(ge=0)
    total: float = Field(ge=0)


class Payment(BaseModel):
    method: str
    amount: float = Field(ge=0)


class Order(BaseModel):
    id: int
    site_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    customer_id: int | None = None
    currency: str = Field(min_length=3, max_length=3)
    lines: list[Line]
    total: float = Field(ge=0)
    payments: list[Payment] = []


class Customer(BaseModel):
    id: int | None = None
    name: str | None = None


class Booking(BaseModel):
    id: int
    site_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    starts_at: datetime
    party_size: int = Field(gt=0)
    customer: Customer = Customer()
    notes: str | None = None


class WebhookEvent(BaseModel):
    event: Literal["order.created", "order.updated", "booking.created", "booking.updated"]
    data: dict


def _now() -> datetime:
    return datetime.now(timezone.utc)


def order_record(o: Order, event_type: str = "CREATED") -> dict:
    return {
        "event_id": event_id("order", o.id, o.updated_at),
        "event_type": event_type,
        "source": "lightspeed",
        "ingested_at": _now(),
        "order_id": o.id,
        "site_id": o.site_id,
        "customer_id": o.customer_id,
        "status": o.status,
        "currency": o.currency,
        "created_at": o.created_at,
        "updated_at": o.updated_at,
        "total_cents": cents(o.total),
        "lines": [{"line_id": l.id, "product_id": l.product_id, "name": l.name,
                   "quantity": l.quantity, "unit_price_cents": cents(l.unit_price),
                   "total_cents": cents(l.total)} for l in o.lines],
        "payments": [{"method": p.method, "amount_cents": cents(p.amount)} for p in o.payments],
    }


def booking_record(b: Booking, event_type: str = "CREATED") -> dict:
    return {
        "event_id": event_id("booking", b.id, b.updated_at),
        "event_type": event_type,
        "source": "lightspeed",
        "ingested_at": _now(),
        "booking_id": b.id,
        "site_id": b.site_id,
        "status": b.status,
        "created_at": b.created_at,
        "updated_at": b.updated_at,
        "starts_at": b.starts_at,
        "party_size": b.party_size,
        "customer_id": b.customer.id,
        "customer_name": b.customer.name,
        "notes": b.notes or None,
    }
