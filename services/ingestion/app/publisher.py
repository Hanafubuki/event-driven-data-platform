"""Publishers: Avro-over-Kafka with Schema Registry, or in-memory for tests."""
from typing import Protocol

from . import config


class Publisher(Protocol):
    def publish(self, topic: str, key: str, record: dict) -> None: ...
    def flush(self) -> None: ...


class InMemoryPublisher:
    def __init__(self):
        self.messages: list[tuple[str, str, dict]] = []

    def publish(self, topic, key, record):
        self.messages.append((topic, key, record))

    def flush(self):
        pass


class KafkaAvroPublisher:
    """One Avro-serializing producer per topic; schemas registered under <topic>-value.

    Schema Registry compatibility (BACKWARD by default) enforces the data contract:
    incompatible schema changes are rejected at registration time.
    """

    SCHEMAS = {config.TOPIC_ORDERS: "order.v1.avsc", config.TOPIC_BOOKINGS: "booking.v1.avsc"}

    def __init__(self):
        from confluent_kafka import SerializingProducer
        from confluent_kafka.schema_registry import SchemaRegistryClient
        from confluent_kafka.schema_registry.avro import AvroSerializer
        from confluent_kafka.serialization import StringSerializer

        sr = SchemaRegistryClient({"url": config.SCHEMA_REGISTRY_URL})
        self._producers = {}
        for topic, fname in self.SCHEMAS.items():
            schema_str = (config.CONTRACTS_DIR / fname).read_text()
            self._producers[topic] = SerializingProducer({
                "bootstrap.servers": config.KAFKA_BOOTSTRAP,
                "enable.idempotence": True,
                "acks": "all",
                "key.serializer": StringSerializer("utf_8"),
                "value.serializer": AvroSerializer(sr, schema_str),
            })

    def publish(self, topic, key, record):
        p = self._producers[topic]
        p.produce(topic=topic, key=key, value=record)
        p.poll(0)

    def flush(self):
        for p in self._producers.values():
            p.flush(10)


def build_publisher() -> Publisher:
    return InMemoryPublisher() if config.PUBLISHER == "memory" else KafkaAvroPublisher()
