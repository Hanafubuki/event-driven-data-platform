from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
H = {"Authorization": "Bearer mock-token"}


def test_requires_auth():
    assert client.get("/v1/companies/me/orders").status_code == 401


def test_orders_paginate():
    r = client.get("/v1/companies/me/orders?per_page=10&page=2", headers=H)
    assert r.status_code == 200
    assert len(r.json()) == 10
    assert r.headers["X-Total-Count"] == "500"
    assert r.json()[0]["id"] == 10_010


def test_deterministic():
    a = client.get("/v1/companies/me/orders?per_page=5", headers=H).json()
    b = client.get("/v1/companies/me/orders?per_page=5", headers=H).json()
    assert a == b


def test_order_totals_consistent():
    for o in client.get("/v1/companies/me/orders?per_page=50", headers=H).json():
        assert round(sum(l["total"] for l in o["lines"]), 2) == o["total"]


def test_bookings_incremental():
    allb = client.get("/v1/companies/me/bookings?per_page=200", headers=H).json()
    cutoff = allb[60]["updated_at"]
    r = client.get(f"/v1/companies/me/bookings?per_page=200&updated_since={cutoff}", headers=H)
    assert 0 < len(r.json()) < len(allb)


def test_emit_without_target():
    r = client.post("/admin/emit?kind=booking&count=3", headers=H).json()
    assert r["generated"] == 3 and r["delivered"] == 0
    assert r["events"][0]["event"] == "booking.created"
