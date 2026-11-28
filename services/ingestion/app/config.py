import os
from pathlib import Path

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:29092")
SCHEMA_REGISTRY_URL = os.getenv("SCHEMA_REGISTRY_URL", "http://schema-registry:8081")
PUBLISHER = os.getenv("PUBLISHER", "kafka")  # "kafka" or "memory" (tests/local)
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "dev-webhook-token")
LIGHTSPEED_URL = os.getenv("LIGHTSPEED_URL", "http://mock-lightspeed:8100")
LIGHTSPEED_TOKEN = os.getenv("LIGHTSPEED_TOKEN", "mock-token")
CONTRACTS_DIR = Path(os.getenv("CONTRACTS_DIR", Path(__file__).resolve().parents[3] / "contracts"))

TOPIC_ORDERS = "pos.orders.v1"
TOPIC_BOOKINGS = "reservations.bookings.v1"
