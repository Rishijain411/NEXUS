"""NEXUS RAG Domain Models.

Document chunking, sparse vector embeddings metadata, and retrieved evidence chunks.
INV-002: System generates unique chunk_id for verifiable evidence tracing.
INV-003: is_synthetic flag on every chunk.
INV-004: all timestamps in UTC.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import date, datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentChunk(BaseModel):
    """A discrete searchable chunk of a regulatory or operational document."""

    model_config = ConfigDict(populate_by_name=True)

    chunk_id: str = Field(
        default_factory=lambda: f"chunk_{uuid.uuid4().hex[:12]}",
        description="Unique chunk identifier used in agent citation references (INV-002)",
    )
    document_id: str = Field(description="Parent document identifier")
    title: str = Field(description="Title of parent publication or SOP")
    publisher: str = Field(description="Publishing authority or agency (e.g. CEA, NDMA, NTPC)")
    publication_date: str | None = Field(
        default=None,
        description="ISO date string (YYYY-MM-DD) or None if unstated",
    )
    source_url: str | None = Field(default=None, description="Public URL or local document reference")
    page_number: int | None = Field(default=None, description="Page number in original document")
    section: str | None = Field(default=None, description="Section heading or clause identifier")
    content: str = Field(description="Textual content of the chunk")
    content_hash: str = Field(description="SHA-256 hash of content for deduplication")
    char_count: int = Field(description="Character length of content")
    is_synthetic: bool = Field(
        default=False,
        description="True if document is a synthetic demonstration procedure (INV-003)",
    )
    ingested_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc),
        description="UTC timestamp when chunk was indexed",
    )

    @field_validator("ingested_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("ingested_at must be UTC-aware. INV-004.")
        return v

    @classmethod
    def create(
        cls,
        document_id: str,
        title: str,
        publisher: str,
        content: str,
        chunk_id: str | None = None,
        publication_date: str | None = None,
        source_url: str | None = None,
        page_number: int | None = None,
        section: str | None = None,
        is_synthetic: bool = False,
    ) -> DocumentChunk:
        """Factory method to construct DocumentChunk with computed hash and length."""
        ch_hash = hashlib.sha256(content.strip().encode("utf-8")).hexdigest()
        cid = chunk_id or f"chunk_{uuid.uuid4().hex[:12]}"
        return cls(
            chunk_id=cid,
            document_id=document_id,
            title=title,
            publisher=publisher,
            publication_date=publication_date,
            source_url=source_url,
            page_number=page_number,
            section=section,
            content=content.strip(),
            content_hash=ch_hash,
            char_count=len(content.strip()),
            is_synthetic=is_synthetic,
            ingested_at=datetime.now(tz=timezone.utc),
        )


class EvidenceChunk(BaseModel):
    """A retrieved document chunk scored by similarity and enriched with freshness metadata."""

    chunk: DocumentChunk
    similarity_score: float = Field(ge=0.0, le=1.0, description="Cosine similarity score (0.0 to 1.0)")
    retrieval_timestamp: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))
    freshness_warning: str | None = Field(
        default=None,
        description="Warning flag if publication date is missing or older than 5 years",
    )

    @property
    def chunk_id(self) -> str:
        return self.chunk.chunk_id

    @property
    def title(self) -> str:
        return self.chunk.title

    @property
    def content(self) -> str:
        return self.chunk.content


class IngestionReport(BaseModel):
    """Report generated upon completing document corpus ingestion."""

    documents_ingested: int
    total_chunks_created: int
    synthetic_chunks_count: int
    real_regulatory_chunks_count: int
    embedding_provider: str
    vector_dimension: int
    index_version: str
    created_at: datetime
