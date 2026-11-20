import math
import re
import json
import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.data.agricultural_knowledge import KNOWLEDGE_DOCUMENTS
from app.models.advisory import CropMitigationPlan
from app.models.plot import FarmPlot
from app.schemas.telemetry import RollingMetricsOut
from app.config import settings

def utc_now():
    return datetime.now(timezone.utc)

class RAGAdvisoryService:
    def __init__(self):
        self.documents = KNOWLEDGE_DOCUMENTS
        self.vocabulary: Dict[str, int] = {}
        self.doc_vectors: List[np.ndarray] = []
        self._build_vector_index()

    def _tokenize(self, text: str) -> List[str]:
        tokens = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
        return tokens

    def _build_vector_index(self):
        """
        Builds a TF-IDF semantic vector space from the curated agricultural literature documents.
        """
        # Build vocabulary
        all_tokens = []
        doc_token_lists = []
        for doc in self.documents:
            combined = f"{doc['crop']} {doc['topic']} {doc['region']} {doc['content']}"
            tokens = self._tokenize(combined)
            doc_token_lists.append(tokens)
            all_tokens.extend(tokens)

        unique_words = sorted(list(set(all_tokens)))
        self.vocabulary = {word: idx for idx, word in enumerate(unique_words)}
        vocab_size = len(self.vocabulary)
        n_docs = len(self.documents)

        # Calculate IDF
        df = np.zeros(vocab_size)
        for tokens in doc_token_lists:
            for term in set(tokens):
                if term in self.vocabulary:
                    df[self.vocabulary[term]] += 1
        idf = np.log((n_docs + 1) / (df + 1)) + 1.0

        # Build normalized TF-IDF vector for each document
        self.doc_vectors = []
        for tokens in doc_token_lists:
            vec = np.zeros(vocab_size)
            for token in tokens:
                if token in self.vocabulary:
                    vec[self.vocabulary[token]] += 1
            # tf * idf
            vec = vec * idf
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            self.doc_vectors.append(vec)

    def _query_vector(self, query: str) -> np.ndarray:
        vocab_size = len(self.vocabulary)
        tokens = self._tokenize(query)
        vec = np.zeros(vocab_size)
        for token in tokens:
            if token in self.vocabulary:
                vec[self.vocabulary[token]] += 1
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec

    def search_literature(self, query: str, crop: Optional[str] = None, top_k: int = 2) -> List[Dict[str, Any]]:
        """
        Performs semantic vector search across agricultural research literature.
        """
        q_vec = self._query_vector(query)
        scores = []
        for i, doc_vec in enumerate(self.doc_vectors):
            cos_sim = float(np.dot(q_vec, doc_vec))
            doc = self.documents[i]
            
            # Boost score if crop matches explicitly
            if crop and (doc["crop"].lower() in crop.lower() or doc["crop"].lower() == "all crops"):
                cos_sim += 0.35
                
            scores.append((cos_sim, doc))

        scores.sort(key=lambda x: x[0], reverse=True)
        return [doc for score, doc in scores[:top_k]]

    def evaluate_and_generate_advisory(
        self, db: Session, plot: FarmPlot, metrics: RollingMetricsOut
    ) -> Optional[CropMitigationPlan]:
        """
        Evaluates micro-climate telemetry anomalies and triggers RAG semantic retrieval
        to synthesize an actionable crop-mitigation advisory plan.
        """
        stress_type = None
        severity = "INFO"

        # Check anomaly triggers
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
            # Optimal climate conditions - no emergency advisory needed
            return None

        # Build semantic search prompt
        search_prompt = (
            f"{plot.crop_type} {stress_type.replace('_', ' ').lower()} "
            f"soil moisture {metrics.avg_soil_moisture}% temp {metrics.max_temperature}C Kenya agriculture"
        )
        matched_docs = self.search_literature(search_prompt, crop=plot.crop_type, top_k=2)

        citations = [doc["citation"] for doc in matched_docs]
        
        # Aggregate actionable recommendations
        recommended_actions = []
        for doc in matched_docs:
            for act in doc.get("recommended_actions", []):
                if act not in recommended_actions:
                    recommended_actions.append(act)

        # Synthesize advisory plan narrative
        narrative = (
            f"Micro-climate stress detected on plot '{plot.plot_name}' ({plot.crop_type}, {plot.acreage} acres). "
            f"Current condition indicates {severity} {stress_type.replace('_', ' ').title()} with average soil moisture at "
            f"{metrics.avg_soil_moisture}% and peak temperature reaching {metrics.max_temperature}°C. "
            f"Based on agricultural extension literature from {', '.join(citations[:2])}, the following rapid mitigation protocol "
            f"is issued to protect crop yield and maintain credit score stability."
        )

        trigger_metrics = {
            "avg_soil_moisture": metrics.avg_soil_moisture,
            "min_soil_moisture": metrics.min_soil_moisture,
            "max_temperature": metrics.max_temperature,
            "avg_temperature": metrics.avg_temperature,
            "heat_stress_index": metrics.avg_heat_stress_index,
            "drought_risk_level": metrics.drought_risk_level
        }

        plan = CropMitigationPlan(
            plot_id=plot.id,
            stress_type=stress_type,
            severity=severity,
            trigger_metrics_json=json.dumps(trigger_metrics),
            ai_mitigation_plan=narrative,
            recommended_actions_json=json.dumps(recommended_actions),
            citations_json=json.dumps(citations),
            created_at=utc_now()
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        return plan

rag_service = RAGAdvisoryService()
