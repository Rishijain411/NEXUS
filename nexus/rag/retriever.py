"""NEXUS Evidence Retriever.

Searches ingested regulatory and procedure document chunks using sparse TF-IDF cosine similarity.
INV-002: Returns system-generated chunk_id and publication metadata for claim grounding.
INV-003: Accurately preserves is_synthetic provenance flag.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from nexus.rag.ingest import DocumentIngestionPipeline, get_ingestion_pipeline
from nexus.rag.models import DocumentChunk, EvidenceChunk

logger = logging.getLogger(__name__)


class EvidenceRetriever:
    """Retrieves ranked evidence document chunks matching a query."""

    def __init__(self, pipeline: DocumentIngestionPipeline | None = None) -> None:
        self.pipeline = pipeline or get_ingestion_pipeline()

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_similarity: float = 0.05,
    ) -> list[EvidenceChunk]:
        """Search the document index and return ranked EvidenceChunks."""
        if not query.strip() or not self.pipeline.chunks:
            return []

        # Encode query using the fitted provider
        query_vec = self.pipeline.provider.encode([query])
        sims = self.pipeline.provider.similarity(query_vec, self.pipeline.doc_matrix)

        # Rank chunks by similarity descending
        ranked_indices = [i for i in range(len(sims)) if sims[i] >= min_similarity]
        ranked_indices.sort(key=lambda idx: sims[idx], reverse=True)

        results: list[EvidenceChunk] = []
        for idx in ranked_indices[:top_k]:
            chunk = self.pipeline.chunks[idx]
            sim_score = round(float(sims[idx]), 4)

            freshness_warn = None
            if not chunk.publication_date:
                freshness_warn = "Document lacks explicit publication_date metadata."

            results.append(
                EvidenceChunk(
                    chunk=chunk,
                    similarity_score=sim_score,
                    retrieval_timestamp=datetime.now(tz=timezone.utc),
                    freshness_warning=freshness_warn,
                )
            )

        return results


_global_retriever: EvidenceRetriever | None = None


def get_evidence_retriever() -> EvidenceRetriever:
    global _global_retriever
    if _global_retriever is None:
        _global_retriever = EvidenceRetriever()
    return _global_retriever
