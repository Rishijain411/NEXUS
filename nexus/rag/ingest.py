"""NEXUS Document Ingestion & Chunking Pipeline.

Implements:
- 512-word chunking with 64-word overlap preserving section headers and sentences
- SHA-256 content deduplication
- Zero-GPU CPU-first TF-IDF vector fitting (ADR-009)
- Generates reproducible DocumentChunk catalog
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from nexus.rag.corpus import RAW_DOCUMENTS
from nexus.rag.models import DocumentChunk, IngestionReport
from nexus.rag.providers import EmbeddingProvider, TfidfEmbeddingProvider

logger = logging.getLogger(__name__)
_REPO_ROOT = Path(__file__).resolve().parents[2]


class DocumentIngestionPipeline:
    """Pipelines documents through chunking, deduplication, and vector indexing."""

    def __init__(
        self,
        provider: EmbeddingProvider | None = None,
        chunk_size_words: int = 200,
        overlap_words: int = 40,
        output_dir: Path | None = None,
    ) -> None:
        self.provider = provider or TfidfEmbeddingProvider()
        self.chunk_size_words = chunk_size_words
        self.overlap_words = overlap_words
        self.output_dir = output_dir or (_REPO_ROOT / "data" / "rag_index")
        self.chunks: list[DocumentChunk] = []
        self.doc_matrix: np.ndarray = np.array([])
        self._fitted = False

    def chunk_text(self, text: str, section_title: str) -> list[str]:
        """Split text into overlapping chunks without breaking mid-sentence."""
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        chunks: list[str] = []
        current_words: list[str] = []

        for sent in sentences:
            words = sent.split()
            if len(current_words) + len(words) > self.chunk_size_words and current_words:
                chunk_str = f"[{section_title}] " + " ".join(current_words)
                chunks.append(chunk_str)
                # Overlap: keep last `overlap_words`
                current_words = current_words[-self.overlap_words:] + words
            else:
                current_words.extend(words)

        if current_words:
            chunk_str = f"[{section_title}] " + " ".join(current_words)
            chunks.append(chunk_str)

        return chunks or [f"[{section_title}] {text.strip()}"]

    def ingest(self, raw_documents: list[dict[str, Any]] | None = None) -> IngestionReport:
        """Ingest all raw documents into indexable chunks and fit embedding provider."""
        docs = raw_documents if raw_documents is not None else RAW_DOCUMENTS
        self.chunks = []
        seen_hashes: set[str] = set()

        chunk_counter = 1
        for doc in docs:
            doc_id = doc["document_id"]
            title = doc["title"]
            pub = doc["publisher"]
            pub_date = doc.get("publication_date")
            src_url = doc.get("source_url")
            is_synth = doc.get("is_synthetic", False)

            for sec in doc.get("sections", []):
                sec_title = sec.get("section", "General")
                pg = sec.get("page_number")
                content = sec.get("content", "")

                text_chunks = self.chunk_text(content, sec_title)
                for t_chunk in text_chunks:
                    chunk = DocumentChunk.create(
                        chunk_id=f"chunk_{doc_id}_{chunk_counter:03d}",
                        document_id=doc_id,
                        title=title,
                        publisher=pub,
                        content=t_chunk,
                        publication_date=pub_date,
                        source_url=src_url,
                        page_number=pg,
                        section=sec_title,
                        is_synthetic=is_synth,
                    )
                    if chunk.content_hash not in seen_hashes:
                        seen_hashes.add(chunk.content_hash)
                        self.chunks.append(chunk)
                        chunk_counter += 1

        # Fit embedding provider
        all_texts = [c.content for c in self.chunks]
        self.provider.fit(all_texts)
        self.doc_matrix = self.provider.encode(all_texts)
        self._fitted = True

        # Save to disk for persistence
        self._save_index()

        synth_count = sum(1 for c in self.chunks if c.is_synthetic)
        reg_count = len(self.chunks) - synth_count

        return IngestionReport(
            documents_ingested=len(docs),
            total_chunks_created=len(self.chunks),
            synthetic_chunks_count=synth_count,
            real_regulatory_chunks_count=reg_count,
            embedding_provider=self.provider.provider_name,
            vector_dimension=self.provider.embedding_dimension,
            index_version="1.0.0",
            created_at=datetime.now(tz=timezone.utc),
        )

    def _save_index(self) -> None:
        """Persist chunk JSON and metadata to disk."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        chunks_json = [c.model_dump(mode="json") for c in self.chunks]
        (self.output_dir / "chunks.json").write_text(json.dumps(chunks_json, indent=2))

        meta = {
            "chunks_count": len(self.chunks),
            "provider_metadata": self.provider.get_metadata(),
            "saved_at": datetime.now(tz=timezone.utc).isoformat(),
        }
        (self.output_dir / "index_meta.json").write_text(json.dumps(meta, indent=2))


# Global singleton instance
_global_ingestion_pipeline: DocumentIngestionPipeline | None = None


def get_ingestion_pipeline() -> DocumentIngestionPipeline:
    global _global_ingestion_pipeline
    if _global_ingestion_pipeline is None:
        _global_ingestion_pipeline = DocumentIngestionPipeline()
        _global_ingestion_pipeline.ingest()
    return _global_ingestion_pipeline
