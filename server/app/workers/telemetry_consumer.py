import json
import logging
import signal
import time

from app.config import settings
from app.core.database import SessionLocal
from app.services.event_broker import EventBrokerService

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("kilimo.telemetry_consumer")

_running = True


def _handle_shutdown(signum, frame):
    global _running
    logger.info("Received signal %s; shutting down telemetry consumer...", signum)
    _running = False


def run_consumer() -> None:
    signal.signal(signal.SIGINT, _handle_shutdown)
    signal.signal(signal.SIGTERM, _handle_shutdown)

    from kafka import KafkaConsumer

    escaped_topic_prefix = settings.KAFKA_TOPIC_PREFIX.replace(".", r"\.")
    topic_pattern = "^" + escaped_topic_prefix + r"\..*"
    servers = settings.KAFKA_BOOTSTRAP_SERVERS.split(",")

    while _running:
        consumer = None
        try:
            consumer = KafkaConsumer(
                bootstrap_servers=servers,
                group_id=settings.KAFKA_CONSUMER_GROUP,
                auto_offset_reset="latest",
                enable_auto_commit=True,
                value_deserializer=lambda raw: json.loads(raw.decode("utf-8")),
                consumer_timeout_ms=1000,
            )
            consumer.subscribe(pattern=topic_pattern)
            logger.info("Subscribed to topics matching %s on %s", topic_pattern, servers)

            while _running:
                records = consumer.poll(timeout_ms=1000)
                for _tp, messages in records.items():
                    for msg in messages:
                        db = SessionLocal()
                        try:
                            result = EventBrokerService.process_telemetry_event(db, msg.value)
                            logger.info("Processed streamed event on %s: %s", msg.topic, result)
                        except Exception as exc:
                            logger.exception("Error processing message on %s: %s", msg.topic, exc)
                        finally:
                            db.close()
        except Exception as exc:
            logger.warning("Kafka consumer connection error (%s); retrying in 5s...", exc)
            time.sleep(5)
        finally:
            if consumer is not None:
                consumer.close()


if __name__ == "__main__":
    run_consumer()
