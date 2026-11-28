import json

import fastavro
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.models import Booking, Order, booking_record, order_record
from tests.conftest import ROOT, gen

H = {"X-Webhook-Token": config.WEBHOOK_TOKEN}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _schema(name):
    return fastavro.parse_schema(json.loads((ROOT / "contracts" / name).read_text()))


def test_contracts_are_valid_avro():
    _schema("order.v1.avsc")
    _schema("booking.v1.avsc")


@pytest.mark.parametrize("i", range(25))
def test_mock_records_conform_to_contracts(i):
    fastavro.validation.validate(order_record(Order.model_validate(gen.make_order(i))),
                                 _schema("order.v1.avsc"))
    fastavro.validation.validate(booking_record(Booking.model_validate(gen.make_booking(i))),
                                 _schema("booking.v1.avsc"))


def test_records_roundtrip_through_avro():
    import io
    schema = _schema("order.v1.avsc")
    rec = order_record(Order.model_validate(gen.make_order(3)))
    buf = io.BytesIO()
    fastavro.schemaless_writer(buf, schema, rec)
    buf.seek(0)
    out = fastavro.schemaless_reader(buf, schema)
    assert out["order_id"] == rec["order_id"] and out["total_cents"] == rec["total_cents"]


def test_event_id_is_deterministic():
    o = Order.model_validate(gen.make_order(1))
    assert order_record(o)["event_id"] == order_record(o)["event_id"]


def test_webhook_requires_token(client):
    r = client.post("/webhooks/lightspeed", json={"event": "order.created", "data": {}})
    assert r.status_code == 401


def test_webhook_publishes_order(client):
    ev = {"event": "order.created", "data": gen.make_order(7)}
    r = client.post("/webhooks/lightspeed", json=ev, headers=H)
    assert r.status_code == 202
    topic, key, rec = app.state.publisher.messages[-1]
    assert topic == config.TOPIC_ORDERS and key == "10007"
    assert rec["event_id"] == r.json()["event_id"]


def test_webhook_publishes_booking(client):
    ev = {"event": "booking.updated", "data": gen.make_booking(2)}
    assert client.post("/webhooks/lightspeed", json=ev, headers=H).status_code == 202
    topic, _, rec = app.state.publisher.messages[-1]
    assert topic == config.TOPIC_BOOKINGS and rec["event_type"] == "UPDATED"


def test_invalid_payload_rejected_and_not_published(client):
    bad = gen.make_order(1)
    bad["lines"][0]["quantity"] = 0
    before = len(app.state.publisher.messages)
    r = client.post("/webhooks/lightspeed", json={"event": "order.created", "data": bad}, headers=H)
    assert r.status_code == 422
    assert len(app.state.publisher.messages) == before


def test_unknown_event_type_rejected(client):
    r = client.post("/webhooks/lightspeed", json={"event": "order.deleted", "data": {}}, headers=H)
    assert r.status_code == 422
