"""NEXUS RAG Embedding Provider Abstraction.

ADR-009: Decouples vector representation from retrieval engine.
Provides a first-class, deterministic, CPU-only TF-IDF sparse vector provider
with cosine similarity scoring and zero external network or GPU dependencies.

Note on Terminology (ADR-009):
  TF-IDF produces SPARSE VECTOR REPRESENTATIONS, not dense embeddings.
"""

from __future__ import annotations

import math
import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

import numpy as np


class EmbeddingProvider(ABC):
    """Abstract interface for document embedding and sparse representation providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Name of the embedding provider."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Model identifier."""

    @property
    @abstractmethod
    def model_version(self) -> str:
        """Version string."""

    @property
    @abstractmethod
    def embedding_dimension(self) -> int:
        """Dimensionality of the vector space."""

    @property
    @abstractmethod
    def is_sparse(self) -> bool:
        """True for sparse representations (like TF-IDF), False for dense embeddings."""

    @abstractmethod
    def fit(self, texts: list[str]) -> EmbeddingProvider:
        """Fit vocabulary and inverse document frequencies on corpus."""

    @abstractmethod
    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode a list of text strings into vector representations."""

    @abstractmethod
    def similarity(self, query_vec: np.ndarray, doc_matrix: np.ndarray) -> np.ndarray:
        """Compute cosine similarity scores between query vector and document matrix."""

    def get_metadata(self) -> dict[str, Any]:
        """Return provenance metadata describing the embedding configuration."""
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "embedding_dimension": self.embedding_dimension,
            "is_sparse_representation": self.is_sparse,
            "created_at": datetime.now(tz=timezone.utc).isoformat(),
        }


class TfidfEmbeddingProvider(EmbeddingProvider):
    """Deterministic, CPU-only TF-IDF Sparse Vector Provider.

    Computes sublinear term-frequency inverse-document-frequency sparse vectors
    using pure NumPy. Guarantees 100% reproducible similarity scoring and ranking
    with zero GPU or external API dependencies (ADR-009).
    """

    def __init__(self, min_df: int = 1, max_features: int = 2048) -> None:
        self.min_df = min_df
        self.max_features = max_features
        self.vocabulary_: dict[str, int] = {}
        self.idf_: np.ndarray | None = None
        self._dim = 0

    @property
    def provider_name(self) -> str:
        return "nexus_cpu_tfidf"

    @property
    def model_name(self) -> str:
        return "sublinear_tfidf_sparse"

    @property
    def model_version(self) -> str:
        return "1.0.0"

    @property
    def embedding_dimension(self) -> int:
        return self._dim

    @property
    def is_sparse(self) -> bool:
        return True

    def _tokenize(self, text: str) -> list[str]:
        """Clean and tokenize text into lowercase alphanumeric tokens."""
        return re.findall(r"\b[a-z0-9_]{2,}\b", text.lower())

    def fit(self, texts: list[str]) -> TfidfEmbeddingProvider:
        """Build vocabulary and compute smoothed IDF scores across text corpus."""
        if not texts:
            self.vocabulary_ = {}
            self.idf_ = np.array([])
            self._dim = 0
            return self

        doc_count = len(texts)
        term_doc_freq: dict[str, int] = {}

        for text in texts:
            tokens = set(self._tokenize(text))
            for tok in tokens:
                term_doc_freq[tok] = term_doc_freq.get(tok, 0) + 1

        # Filter by min_df and sort by frequency
        sorted_terms = [
            t for t, df in sorted(term_doc_freq.items(), key=lambda x: x[1], reverse=True)
            if df >= self.min_df
        ][:self.max_features]

        self.vocabulary_ = {term: idx for idx, term in enumerate(sorted_terms)}
        self._dim = len(self.vocabulary_)

        # Smooth IDF: ln((1 + N) / (1 + df)) + 1
        idfs = []
        for term in sorted_terms:
            df = term_doc_freq[term]
            idf = math.log((1.0 + doc_count) / (1.0 + df)) + 1.0
            idfs.append(idf)

        self.idf_ = np.array(idfs, dtype=np.float64)
        return self

    def encode(self, texts: list[str]) -> np.ndarray:
        """Convert texts into L2-normalized sparse TF-IDF vectors."""
        if not self.vocabulary_ or self.idf_ is None:
            return np.zeros((len(texts), 0), dtype=np.float64)

        N = len(texts)
        D = len(self.vocabulary_)
        matrix = np.zeros((N, D), dtype=np.float64)

        for i, text in enumerate(texts):
            tokens = self._tokenize(text)
            if not tokens:
                continue

            # Compute term frequencies
            tf_counts: dict[str, int] = {}
            for t in tokens:
                if t in self.vocabulary_:
                    tf_counts[t] = tf_counts.get(t, 0) + 1

            for t, count in tf_counts.items():
                col_idx = self.vocabulary_[t]
                # Sublinear TF scaling: 1 + ln(count)
                tf_val = 1.0 + math.log(count)
                matrix[i, col_idx] = tf_val * self.idf_[col_idx]

            # L2 Normalize row
            norm = np.linalg.norm(matrix[i])
            if norm > 0:
                matrix[i] /= norm

        return matrix

    def similarity(self, query_vec: np.ndarray, doc_matrix: np.ndarray) -> np.ndarray:
        """Compute cosine similarity via dot product of L2-normalized vectors."""
        if query_vec.ndim == 1:
            query_vec = query_vec.reshape(1, -1)

        if doc_matrix.shape[0] == 0 or doc_matrix.shape[1] == 0:
            return np.zeros((0,), dtype=np.float64)

        # Dot product of unit vectors equals cosine similarity
        sims = np.dot(doc_matrix, query_vec.T).flatten()
        return np.clip(sims, 0.0, 1.0)
