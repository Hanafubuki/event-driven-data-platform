"""Mock Lightspeed (Kounta-style) API for orders and bookings.

Pagination follows Kounta's style: ?page=N&per_page=M, with an
X-Total-Count header. ?updated_since=<ISO8601> supports incremental pulls.
"""
import os
import itertools

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response

from . import generator as gen

SEED = int(os.getenv("MOCK_SEED", "42"))
TOKEN = os.getenv("MOCK_API_TOKEN", "mock-token")
WEBHOOK_TARGET_URL = os.getenv("WEBHOOK_TARGET_URL", "")
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "dev-webhook-token")
N_ORDERS, N_BOOKINGS = 500, 120

app = FastAPI(title="Mock Lightspeed API", version="0.1.0")
_counter = itertools.count(N_ORDERS)  # ids for events emitted via /admin/emit


def auth(authorization: str = Header(default="")):
    if authorization != f"Bearer {TOKEN}":
        raise HTTPException(401, "Invalid or missing bearer token")


def _page(items, page, per_page, updated_since, response):
    if updated_since:
        items = [x for x in items if x["updated_at"] >= updated_since]
    response.headers["X-Total-Count"] = str(len(items))
    start = (page - 1) * per_page
    return items[start:start + per_page]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/v1/companies/me/sites", dependencies=[Depends(auth)])
def sites():
    return gen.SITES


@app.get("/v1/companies/me/orders", dependencies=[Depends(auth)])
def orders(response: Response, page: int = Query(1, ge=1),
           per_page: int = Query(50, ge=1, le=200), updated_since: str | None = None):
    items = [gen.make_order(i, SEED) for i in range(N_ORDERS)]
    return _page(items, page, per_page, updated_since, response)


@app.get("/v1/companies/me/bookings", dependencies=[Depends(auth)])
def bookings(response: Response, page: int = Query(1, ge=1),
             per_page: int = Query(50, ge=1, le=200), updated_since: str | None = None):
    items = [gen.make_booking(i, SEED) for i in range(N_BOOKINGS)]
    return _page(items, page, per_page, updated_since, response)


@app.post("/admin/emit", dependencies=[Depends(auth)])
def emit(kind: str = "order", count: int = 1):
    """Generate new events and POST them to WEBHOOK_TARGET_URL (if configured)."""
    if kind not in ("order", "booking"):
        raise HTTPException(400, "kind must be 'order' or 'booking'")
    events = []
    for _ in range(count):
        i = next(_counter)
        payload = gen.make_order(i, SEED) if kind == "order" else gen.make_booking(i, SEED)
        events.append({"event": f"{kind}.created", "data": payload})
    delivered = 0
    if WEBHOOK_TARGET_URL:
        for ev in events:
            try:
                httpx.post(WEBHOOK_TARGET_URL, json=ev, timeout=5,
                           headers={"X-Webhook-Token": WEBHOOK_TOKEN}).raise_for_status()
                delivered += 1
            except httpx.HTTPError:
                pass
    return {"generated": len(events), "delivered": delivered, "events": events}
