import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
import numpy as np
from sqlalchemy.orm import Session

from app.config import settings
from app.data.agricultural_knowledge import KNOWLEDGE_DOCUMENTS
from app.models.advisory import CropMitigationPlan
from app.models.knowledge import IS_POSTGRES, KnowledgeChunk
from app.models.plot import FarmPlot
from app.schemas.advisory import KnowledgeDocumentIn, KnowledgeStatsOut
from app.schemas.telemetry import RollingMetricsOut

logger = logging.getLogger(__name__)


def utc_now():
    return datetime.now(timezone.utc)


def chunk_text(text: str, chunk_size: int = 350, overlap: int = 60) -> List[str]:
    """
    Split agronomic literature text into overlapping character-bounded word chunks.
    """
    cleaned = " ".join(text.split())
    if len(cleaned) <= chunk_size:
        return [cleaned] if cleaned else []

    words = cleaned.split(" ")
    chunks: List[str] = []
    start = 0
    while start < len(words):
        current: List[str] = []
        length = 0
        idx = start
        while idx < len(words):
            word = words[idx]
            added = len(word) + (1 if current else 0)
            if current and length + added > chunk_size:
                break
            current.append(word)
            length += added
            idx += 1
        chunks.append(" ".join(current))
        if idx >= len(words):
            break
        # Step back approximately `overlap` characters for context continuity
        back_chars = 0
        next_start = idx
        while next_start > start + 1 and back_chars < overlap:
            next_start -= 1
            back_chars += len(words[next_start]) + 1
        start = max(start + 1, next_start)
    return chunks


def _hash_feature(token: str, dim: int) -> tuple[int, float]:
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
    raw = int.from_bytes(digest, "little")
    bucket = raw % dim
    sign = 1.0 if ((raw >> 8) & 1) == 0 else -1.0
    return bucket, sign


def embed_text(text: str, dim: int = settings.VECTOR_EMBEDDING_DIM) -> List[float]:
    """
    Generate a deterministic L2-normalized dense semantic vector (word unigrams,
    bigrams, and character trigrams) suitable for persistent pgvector/SQLite similarity search.
    """
    tokens = re.findall(r"[a-z0-9]{2,}", text.lower())
    vec = np.zeros(dim, dtype=np.float32)

    for i, tok in enumerate(tokens):
        b, s = _hash_feature(f"u:{tok}", dim)
        vec[b] += s * 1.0

        if i + 1 < len(tokens):
            b2, s2 = _hash_feature(f"b:{tok}_{tokens[i + 1]}", dim)
            vec[b2] += s2 * 0.8

        if len(tok) >= 4:
            for c_idx in range(len(tok) - 2):
                trigram = tok[c_idx : c_idx + 3]
                b3, s3 = _hash_feature(f"c:{trigram}", dim)
                vec[b3] += s3 * 0.3

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec = vec / norm
    return [round(float(x), 6) for x in vec]


class RAGAdvisoryService:
    def __init__(self):
        self.documents = KNOWLEDGE_DOCUMENTS
        self._memory_chunks: List[Dict[str, Any]] = []
        self._build_memory_chunks()

    def _build_memory_chunks(self) -> None:
        self._memory_chunks = []
        for doc in self.documents:
            chunks = chunk_text(
                doc["content"],
                chunk_size=settings.RAG_CHUNK_SIZE,
                overlap=settings.RAG_CHUNK_OVERLAP,
            )
            for idx, text in enumerate(chunks):
                enriched = f"{doc['crop']} {doc['topic']} {doc['region']} {text}"
                self._memory_chunks.append(
                    {
                        "doc_id": doc["id"],
                        "chunk_index": idx,
                        "crop": doc["crop"],
                        "topic": doc["topic"],
                        "region": doc["region"],
                        "citation": doc["citation"],
                        "content": text,
                        "recommended_actions": doc.get("recommended_actions", []),
                        "embedding": np.array(embed_text(enriched), dtype=np.float32),
                    }
                )

    def index_document(self, db: Session, doc: KnowledgeDocumentIn) -> int:
        """
        Chunk, embed, and persist an agronomic literature document into the vector store.
        Replaces prior chunks if doc.id already exists.
        """
        db.query(KnowledgeChunk).filter(KnowledgeChunk.doc_id == doc.id).delete()
        chunks = chunk_text(
            doc.content,
            chunk_size=settings.RAG_CHUNK_SIZE,
            overlap=settings.RAG_CHUNK_OVERLAP,
        )
        actions_json = json.dumps(doc.recommended_actions)

        for idx, text in enumerate(chunks):
            enriched = f"{doc.crop} {doc.topic} {doc.region} {text}"
            vector = embed_text(enriched)
            row = KnowledgeChunk(
                doc_id=doc.id,
                chunk_index=idx,
                crop=doc.crop,
                topic=doc.topic,
                region=doc.region,
                citation=doc.citation,
                content=text,
                recommended_actions_json=actions_json,
                embedding=vector if IS_POSTGRES else json.dumps(vector),
            )
            db.add(row)

        db.commit()
        return len(chunks)

    def ensure_seeded(self, db: Session) -> None:
        """
        Ensure the persistent vector store is populated with baseline Kenyan agronomic docs.
        """
        if db.query(KnowledgeChunk.id).first() is not None:
            return
        for doc in self.documents:
            self.index_document(db, KnowledgeDocumentIn(**doc))

    def get_knowledge_stats(self, db: Session) -> KnowledgeStatsOut:
        self.ensure_seeded(db)
        rows = db.query(KnowledgeChunk.doc_id, KnowledgeChunk.crop).all()
        doc_ids = {r[0] for r in rows}
        crops = sorted({r[1] for r in rows})
        return KnowledgeStatsOut(
            vector_backend="pgvector" if IS_POSTGRES else "sqlite_vector_json",
            embedding_dimension=settings.VECTOR_EMBEDDING_DIM,
            total_documents=len(doc_ids),
            total_chunks=len(rows),
            crops_indexed=crops,
        )

    def _deduplicate_ranked(
        self, scored_chunks: List[tuple[float, Dict[str, Any]]], top_k: int
    ) -> List[Dict[str, Any]]:
        scored_chunks.sort(key=lambda item: item[0], reverse=True)
        seen_docs = set()
        results: List[Dict[str, Any]] = []
        for sim, item in scored_chunks:
            doc_id = item["doc_id"]
            if doc_id in seen_docs:
                continue
            seen_docs.add(doc_id)
            results.append(
                {
                    "id": doc_id,
                    "crop": item["crop"],
                    "topic": item["topic"],
                    "region": item["region"],
                    "citation": item["citation"],
                    "content": item["content"],
                    "recommended_actions": item["recommended_actions"],
                    "similarity_score": round(sim, 4),
                }
            )
            if len(results) >= top_k:
                break
        return results

    def search_literature(
        self,
        query: str,
        crop: Optional[str] = None,
        top_k: int = 2,
        db: Optional[Session] = None,
    ) -> List[Dict[str, Any]]:
        """
        Perform vector similarity search across persisted agricultural literature chunks.
        Uses pgvector cosine_distance on PostgreSQL or NumPy cosine similarity on SQLite/in-memory.
        """
        q_vec = np.array(embed_text(query), dtype=np.float32)

        if db is None:
            scored = []
            for ch in self._memory_chunks:
                sim = float(np.dot(q_vec, ch["embedding"]))
                if crop and (ch["crop"].lower() in crop.lower() or ch["crop"].lower() == "all crops"):
                    sim += 0.25
                scored.append((sim, ch))
            return self._deduplicate_ranked(scored, top_k=top_k)

        self.ensure_seeded(db)
        scored_chunks: List[tuple[float, Dict[str, Any]]] = []

        if IS_POSTGRES:
            q_list = q_vec.tolist()
            distance_expr = KnowledgeChunk.embedding.cosine_distance(q_list)
            rows = (
                db.query(KnowledgeChunk, (1.0 - distance_expr).label("similarity"))
                .order_by(distance_expr)
                .limit(max(top_k * 4, 12))
                .all()
            )
            for row, sim in rows:
                score = float(sim or 0.0)
                if crop and (row.crop.lower() in crop.lower() or row.crop.lower() == "all crops"):
                    score += 0.25
                scored_chunks.append(
                    (
                        score,
                        {
                            "doc_id": row.doc_id,
                            "crop": row.crop,
                            "topic": row.topic,
                            "region": row.region,
                            "citation": row.citation,
                            "content": row.content,
                            "recommended_actions": json.loads(row.recommended_actions_json or "[]"),
                        },
                    )
                )
        else:
            rows = db.query(KnowledgeChunk).all()
            for row in rows:
                if not row.embedding:
                    continue
                emb = np.array(json.loads(row.embedding), dtype=np.float32)
                score = float(np.dot(q_vec, emb))
                if crop and (row.crop.lower() in crop.lower() or row.crop.lower() == "all crops"):
                    score += 0.25
                scored_chunks.append(
                    (
                        score,
                        {
                            "doc_id": row.doc_id,
                            "crop": row.crop,
                            "topic": row.topic,
                            "region": row.region,
                            "citation": row.citation,
                            "content": row.content,
                            "recommended_actions": json.loads(row.recommended_actions_json or "[]"),
                        },
                    )
                )

        return self._deduplicate_ranked(scored_chunks, top_k=top_k)

    def _synthesize_narrative(
        self,
        plot: FarmPlot,
        metrics: RollingMetricsOut,
        stress_type: str,
        severity: str,
        matched_docs: List[Dict[str, Any]],
    ) -> str:
        citations = [doc["citation"] for doc in matched_docs]
        fallback = (
            f"Micro-climate stress detected on plot '{plot.plot_name}' ({plot.crop_type}, {plot.acreage} acres). "
            f"Current condition indicates {severity} {stress_type.replace('_', ' ').title()} with average soil moisture at "
            f"{metrics.avg_soil_moisture}% and peak temperature reaching {metrics.max_temperature}°C. "
            f"Based on agricultural extension literature from {', '.join(citations[:2])}, the following rapid mitigation protocol "
            f"is issued to protect crop yield and maintain credit score stability."
        )

        if not settings.OPENAI_API_KEY:
            return fallback

        evidence_text = "\n".join(
            f"- {doc['citation']}: {doc['content']}" for doc in matched_docs
        )
        prompt = (
            f"Plot: {plot.plot_name} ({plot.crop_type}, {plot.acreage} acres). "
            f"Stress: {severity} {stress_type}. Avg soil moisture: {metrics.avg_soil_moisture}%, "
            f"Peak temp: {metrics.max_temperature}°C, Drought risk: {metrics.drought_risk_level}.\n"
            f"Agronomic Evidence:\n{evidence_text}\n"
            "Write a concise 3-sentence mitigation advisory grounded only in the evidence above."
        )
        try:
            res = httpx.post(
                f"{settings.LLM_API_BASE.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are an agronomist advising Kenyan smallholder farmers."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 220,
                },
                timeout=8.0,
            )
            if res.status_code == 200:
                text = res.json()["choices"][0]["message"]["content"].strip()
                if text:
                    return text
        except Exception as exc:
            logger.warning("LLM synthesis unavailable (%s); using deterministic synthesis.", exc)
        return fallback

    def evaluate_and_generate_advisory(
        self, db: Session, plot: FarmPlot, metrics: RollingMetricsOut
    ) -> Optional[CropMitigationPlan]:
        """
        Evaluate micro-climate telemetry anomalies and trigger vector RAG retrieval
        to synthesize an actionable crop-mitigation advisory plan.
        """
        stress_type = None
        severity = "INFO"

        if metrics.avg_soil_moisture < settings.CRITICAL_SOIL_MOISTURE_MIN or metrics.drought_risk_level == "CRITICAL":
            stress_type = "DROUGHT_STRESS"
            severity = "CRITICAL"
        elif metrics.avg_soil_moisture < settings.OPTIMAL_SOIL_MOISTURE_MIN or metrics.drought_risk_level == "HIGH":
            stress_type = "DROUGHT_STRESS"
            severity = "WARNING"
        elif metrics.max_temperature >= settings.CRITICAL_HEAT_STRESS_TEMP or metrics.heat_stress_level == "SEVERE":
            stress_type = "HEAT_STRESS"
            severity = "CRITICAL"
        elif metrics.max_temperature >= settings.MAX_HEAT_STRESS_TEMP:
            stress_type = "HEAT_STRESS"
            severity = "WARNING"
        elif metrics.avg_soil_moisture > 80.0:
            stress_type = "EXCESS_PRECIPITATION"
            severity = "WARNING"

        if not stress_type:
            return None

        search_prompt = (
            f"{plot.crop_type} {stress_type.replace('_', ' ').lower()} "
            f"soil moisture {metrics.avg_soil_moisture}% temp {metrics.max_temperature}C Kenya agriculture"
        )
        matched_docs = self.search_literature(search_prompt, crop=plot.crop_type, top_k=2, db=db)

        citations = [doc["citation"] for doc in matched_docs]
        recommended_actions: List[str] = []
        for doc in matched_docs:
            for act in doc.get("recommended_actions", []):
                if act not in recommended_actions:
                    recommended_actions.append(act)

        narrative = self._synthesize_narrative(plot, metrics, stress_type, severity, matched_docs)

        trigger_metrics = {
            "avg_soil_moisture": metrics.avg_soil_moisture,
            "min_soil_moisture": metrics.min_soil_moisture,
            "max_temperature": metrics.max_temperature,
            "avg_temperature": metrics.avg_temperature,
            "heat_stress_index": metrics.avg_heat_stress_index,
            "drought_risk_level": metrics.drought_risk_level,
        }

        plan = CropMitigationPlan(
            plot_id=plot.id,
            stress_type=stress_type,
            severity=severity,
            trigger_metrics_json=json.dumps(trigger_metrics),
            ai_mitigation_plan=narrative,
            recommended_actions_json=json.dumps(recommended_actions),
            citations_json=json.dumps(citations),
            created_at=utc_now(),
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        return plan


rag_service = RAGAdvisoryService()
