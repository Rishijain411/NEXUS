"""Unit and integration tests for RAG Document Ingestion & Evidence Retrieval (M17).

Verifies:
- Deterministic TF-IDF sparse vector representation and ranking (ADR-009).
- Deduplication via SHA-256 content hashing.
- Edge cases: empty corpus, empty query, duplicate documents, irrelevant queries.
- Provenance tracking (INV-002, INV-003, INV-004).
"""

from __future__ import annotations

import pytest

from nexus.rag.corpus import RAW_DOCUMENTS
from nexus.rag.ingest import DocumentIngestionPipeline
from nexus.rag.models import DocumentChunk
from nexus.rag.providers import TfidfEmbeddingProvider
from nexus.rag.retriever import EvidenceRetriever


class TestRAGRetriever:
    """Test suite for RAG Ingestion and Evidence Retrieval."""

    def test_ingestion_pipeline_success(self) -> None:
        pipeline = DocumentIngestionPipeline()
        report = pipeline.ingest()

        assert report.documents_ingested >= 8
        assert report.total_chunks_created >= 8
        assert report.synthetic_chunks_count == 5
        assert report.real_regulatory_chunks_count >= 5
        assert report.embedding_provider == "nexus_cpu_tfidf"
        assert report.vector_dimension > 50

    def test_deterministic_retrieval_and_ranking(self) -> None:
        """Assert identical query produces identical ranking across independent runs."""
        pipeline1 = DocumentIngestionPipeline()
        pipeline1.ingest()
        retriever1 = EvidenceRetriever(pipeline1)

        pipeline2 = DocumentIngestionPipeline()
        pipeline2.ingest()
        retriever2 = EvidenceRetriever(pipeline2)

        q = "critical coal stock threshold 7 days"
        results1 = retriever1.search(q, top_k=3)
        results2 = retriever2.search(q, top_k=3)

        assert len(results1) == len(results2)
        for r1, r2 in zip(results1, results2):
            assert r1.chunk_id == r2.chunk_id
            assert r1.similarity_score == pytest.approx(r2.similarity_score, abs=1e-5)

    def test_deduplication_of_duplicate_documents(self) -> None:
        """Assert identical content generates identical hash and is deduplicated."""
        dup_docs = [
            RAW_DOCUMENTS[0],
            RAW_DOCUMENTS[0],  # Exact duplicate
        ]
        pipeline = DocumentIngestionPipeline()
        report = pipeline.ingest(raw_documents=dup_docs)

        # Chunks from duplicate doc should be deduplicated
        assert len(pipeline.chunks) == len(RAW_DOCUMENTS[0]["sections"])

    def test_empty_query_returns_empty_list(self) -> None:
        retriever = EvidenceRetriever()
        assert retriever.search("") == []
        assert retriever.search("   ") == []

    def test_empty_corpus_handling(self) -> None:
        pipeline = DocumentIngestionPipeline()
        pipeline.ingest(raw_documents=[])
        retriever = EvidenceRetriever(pipeline)
        assert retriever.search("coal stock") == []

    def test_irrelevant_query_handling(self) -> None:
        retriever = EvidenceRetriever()
        results = retriever.search("quantum computer superconducting qubits in cryogenic vacuum", min_similarity=0.3)
        # Should return no matches or very low score
        assert len(results) == 0

    def test_provenance_and_synthetic_labeling_preservation(self) -> None:
        retriever = EvidenceRetriever()
        # Query matching synthetic SOP
        synth_results = retriever.search("wagon tippler railhead unloading protocol", top_k=1)
        assert len(synth_results) > 0
        assert synth_results[0].chunk.is_synthetic is True
        assert "[SYNTHETIC DEMO DOCUMENT]" in synth_results[0].chunk.title

        # Query matching real CEA regulation
        cea_results = retriever.search("normative coal stock 1000 km remote plant", top_k=1)
        assert len(cea_results) > 0
        assert cea_results[0].chunk.is_synthetic is False
        assert cea_results[0].chunk.publisher == "Central Electricity Authority, Ministry of Power, Government of India"

    def test_sparse_vector_provider_metadata(self) -> None:
        provider = TfidfEmbeddingProvider()
        meta = provider.get_metadata()
        assert meta["provider"] == "nexus_cpu_tfidf"
        assert meta["is_sparse_representation"] is True
