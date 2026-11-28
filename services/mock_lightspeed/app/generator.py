"""Deterministic fake data shaped like Lightspeed (Kounta) orders and bookings."""
import random
from datetime import datetime, timedelta, timezone

SITES = [
    {"id": 1, "name": "Harbour Bistro", "timezone": "Europe/Zurich"},
    {"id": 2, "name": "Old Town Kitchen", "timezone": "Europe/Zurich"},
]
PRODUCTS = [
    (101, "Margherita Pizza", 18.5), (102, "Caesar Salad", 14.0),
    (103, "Ribeye Steak", 38.0), (104, "House Red (glass)", 9.5),
    (105, "Espresso", 4.0), (106, "Tiramisu", 9.0),
]
FIRST = ["Anna", "Luca", "Marie", "Jonas", "Sofia", "Noah", "Elena", "Tim"]
LAST = ["Meier", "Rossi", "Keller", "Weber", "Bianchi", "Fischer", "Huber", "Moser"]
BASE = datetime(2026, 11, 1, 11, 0, tzinfo=timezone.utc)


def _iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


def make_order(i: int, seed: int = 42) -> dict:
    rng = random.Random(seed * 100_003 + i)
    created = BASE + timedelta(minutes=17 * i)
    lines = []
    for n in range(rng.randint(1, 5)):
        pid, name, price = rng.choice(PRODUCTS)
        qty = rng.randint(1, 3)
        lines.append({"id": n + 1, "product_id": pid, "name": name,
                      "quantity": qty, "unit_price": price,
                      "total": round(qty * price, 2)})
    total = round(sum(l["total"] for l in lines), 2)
    return {
        "id": 10_000 + i,
        "site_id": rng.choice(SITES)["id"],
        "status": rng.choice(["COMPLETE"] * 8 + ["CANCELLED"]),
        "created_at": _iso(created),
        "updated_at": _iso(created + timedelta(minutes=rng.randint(5, 60))),
        "customer_id": 500 + rng.randint(0, 40),
        "currency": "CHF",
        "lines": lines,
        "total": total,
        "payments": [{"method": rng.choice(["CARD", "CASH", "TWINT"]), "amount": total}],
    }


def make_booking(i: int, seed: int = 42) -> dict:
    rng = random.Random(seed * 200_011 + i)
    created = BASE + timedelta(hours=3 * i)
    start = created + timedelta(days=rng.randint(0, 14), hours=rng.randint(1, 8))
    return {
        "id": 20_000 + i,
        "site_id": rng.choice(SITES)["id"],
        "status": rng.choice(["CONFIRMED"] * 6 + ["SEATED", "NO_SHOW", "CANCELLED"]),
        "created_at": _iso(created),
        "updated_at": _iso(created + timedelta(minutes=rng.randint(0, 600))),
        "starts_at": _iso(start),
        "party_size": rng.randint(1, 8),
        "customer": {"id": 500 + rng.randint(0, 40),
                     "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}"},
        "notes": rng.choice(["", "", "Window table", "Allergy: nuts", "Birthday"]),
    }
