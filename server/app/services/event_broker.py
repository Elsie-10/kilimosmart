import json
import logging
import re
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.config import settings

logger = logging.getLogger(__name__)


def _slugify(value: Optional[str], default: str = "general") -> str:
    if not value:
        return default
    slug = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return slug or default


def build_topic_name(county: Optional[str], crop_type: Optional[str]) -> str:
    """
    Build a deterministic Kafka/Redpanda topic partitioned by region (county) and crop type.
    Example: kilimo.telemetry.kiambu.maize
    """
    region_slug = _slugify(county, "kenya")
    crop_slug = _slugify(crop_type, "mixed")
    return f"{settings.KAFKA_TOPIC_PREFIX}.{region_slug}.{crop_slug}"


class EventBrokerService:
    """
    Event-driven telemetry publisher and consumer dispatcher.
    Uses Kafka/Redpanda when KAFKA_ENABLED=true and records topic metrics in-process
    with a graceful local fallback when running without an external broker.
    """

    _producer = None
    _topic_counts: Dict[str, int] = {}
    _recent_events: deque = deque(maxlen=100)
    _last_error: Optional[str] = None

    @classmethod
    def _get_producer(cls):
        if not settings.KAFKA_ENABLED:
            return None
        if cls._producer is not None:
            return cls._producer
        try:
            from kafka import KafkaProducer

            cls._producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(","),
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                request_timeout_ms=3000,
                max_block_ms=3000,
            )
            cls._last_error = None
            return cls._producer
        except Exception as exc:
            cls._last_error = str(exc)
            logger.warning("Kafka producer unavailable (%s); using local event log fallback.", exc)
            return None

    @classmethod
    def publish_telemetry_event(
        cls,
        event: Dict[str, Any],
        county: Optional[str] = None,
        crop_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        topic = build_topic_name(county, crop_type)
        partition_key = f"plot:{event.get('plot_id', 'unknown')}"
        envelope = {
            "event_type": "TelemetryIngested",
            "topic": topic,
            "published_at": datetime.now(timezone.utc).isoformat(),
            "payload": event,
        }

        delivered_to_broker = False
        producer = cls._get_producer()
        if producer is not None:
            try:
                future = producer.send(topic, key=partition_key, value=envelope)
                future.get(timeout=3)
                delivered_to_broker = True
            except Exception as exc:
                cls._last_error = str(exc)
                logger.warning("Failed publishing to Kafka topic %s (%s).", topic, exc)

        cls._topic_counts[topic] = cls._topic_counts.get(topic, 0) + 1
        cls._recent_events.appendleft(
            {
                "topic": topic,
                "plot_id": event.get("plot_id"),
                "delivered_to_broker": delivered_to_broker,
                "published_at": envelope["published_at"],
            }
        )
        return {
            "topic": topic,
            "partition_key": partition_key,
            "delivered_to_broker": delivered_to_broker,
        }

    @classmethod
    def process_telemetry_event(cls, db: Session, envelope: Dict[str, Any]) -> Dict[str, Any]:
        """
        Consumer handler invoked by the stream worker (or directly in tests) to
        recompute rolling risk, Eco-Credit Score, and RAG mitigation advisories.
        """
        from app.models.plot import FarmPlot
        from app.services.stream_processor import StreamProcessorService
        from app.services.eco_credit_engine import EcoCreditEngineService
        from app.services.rag_advisory_service import rag_service

        payload = envelope.get("payload", envelope)
        plot_id = int(payload["plot_id"])
        plot = db.query(FarmPlot).filter(FarmPlot.id == plot_id).first()
        if not plot:
            raise ValueError(f"Farm plot {plot_id} not found for streamed event.")

        metrics = StreamProcessorService.calculate_rolling_metrics(db, plot_id)
        score = EcoCreditEngineService.evaluate_plot_credit_score(db, plot_id)
        advisory = rag_service.evaluate_and_generate_advisory(db, plot, metrics)

        return {
            "plot_id": plot_id,
            "drought_risk_level": metrics.drought_risk_level,
            "heat_stress_level": metrics.heat_stress_level,
            "eco_credit_score": score.score,
            "advisory_id": advisory.id if advisory else None,
        }

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        return {
            "kafka_enabled": settings.KAFKA_ENABLED,
            "bootstrap_servers": settings.KAFKA_BOOTSTRAP_SERVERS,
            "topic_prefix": settings.KAFKA_TOPIC_PREFIX,
            "consumer_group": settings.KAFKA_CONSUMER_GROUP,
            "active_topics": dict(cls._topic_counts),
            "total_events_published": sum(cls._topic_counts.values()),
            "recent_events": list(cls._recent_events)[:10],
            "last_broker_error": cls._last_error,
        }

    @classmethod
    def reset_metrics(cls) -> None:
        cls._topic_counts.clear()
        cls._recent_events.clear()
        cls._last_error = None
