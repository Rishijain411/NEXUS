"""NEXUS RAG Package."""

from nexus.rag.corpus import RAW_DOCUMENTS
from nexus.rag.ingest import DocumentIngestionPipeline, get_ingestion_pipeline
from nexus.rag.models import DocumentChunk, EvidenceChunk, IngestionReport
from nexus.rag.providers import EmbeddingProvider, TfidfEmbeddingProvider
from nexus.rag.retriever import EvidenceRetriever, get_evidence_retriever

__all__ = [
    "RAW_DOCUMENTS",
    "DocumentChunk",
    "EvidenceChunk",
    "IngestionReport",
    "EmbeddingProvider",
    "TfidfEmbeddingProvider",
    "DocumentIngestionPipeline",
    "EvidenceRetriever",
    "get_ingestion_pipeline",
    "get_evidence_retriever",
]
