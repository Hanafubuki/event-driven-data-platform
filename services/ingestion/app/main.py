"""Data ingestion API: validates Lightspeed events and publishes them to Kafka."""
import hmac
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import ValidationError

from . import config
from .models import (Booking, Order, WebhookEvent, booking_record, order_record)
from .publisher import build_publisher


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.publisher = build_publisher()
    yield
    app.state.publisher.flush()


app = FastAPI(title="Ingestion API", version="0.1.0", lifespan=lifespan)


def require_token(x_webhook_token: str = Header(default="")):
    if not hmac.compare_digest(x_webhook_token, config.WEBHOOK_TOKEN):
        raise HTTPException(401, "Invalid webhook token")


def _publish(kind: str, data: dict, event_type: str) -> str:
    """Validate then publish; returns the event_id. Raises ValidationError on bad data."""
    pub = app.state.publisher
    if kind == "order":
        rec = order_record(Order.model_validate(data), event_type)
        pub.publish(config.TOPIC_ORDERS, str(rec["order_id"]), rec)
    else:
        rec = booking_record(Booking.model_validate(data), event_type)
        pub.publish(config.TOPIC_BOOKINGS, str(rec["booking_id"]), rec)
    return rec["event_id"]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/webhooks/lightspeed", status_code=202, dependencies=[Depends(require_token)])
def webhook(event: WebhookEvent):
    kind, action = event.event.split(".")
    try:
        eid = _publish(kind, event.data, action.upper())
    except ValidationError as e:
        # Reject loudly so the sender retries / we can alert; nothing invalid reaches Kafka.
        raise HTTPException(422, detail=e.errors(include_url=False, include_context=False))
    app.state.publisher.flush()
    return {"accepted": True, "event_id": eid}


@app.post("/sync", dependencies=[Depends(require_token)])
def sync(kind: str = Query(pattern="^(orders|bookings)$"), updated_since: str | None = None,
         per_page: int = Query(100, ge=1, le=200)):
    """Pull records from Lightspeed (incremental via updated_since) and publish them."""
    headers = {"Authorization": f"Bearer {config.LIGHTSPEED_TOKEN}"}
    published = invalid = page = 0
    singular = kind[:-1]
    with httpx.Client(base_url=config.LIGHTSPEED_URL, headers=headers, timeout=10) as client:
        while True:
            page += 1
            params = {"page": page, "per_page": per_page}
            if updated_since:
                params["updated_since"] = updated_since
            r = client.get(f"/v1/companies/me/{kind}", params=params)
            r.raise_for_status()
            items = r.json()
            for item in items:
                try:
                    _publish(singular, item, "CREATED")
                    published += 1
                except ValidationError:
                    invalid += 1
            if len(items) < per_page:
                break
    app.state.publisher.flush()
    return {"kind": kind, "published": published, "invalid": invalid}
