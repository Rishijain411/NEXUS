# Architectural Decision Record: ADR-009
## CPU-First Sparse TF-IDF RAG Architecture

### Status
Accepted

### Context
NEXUS must be capable of full local development, testing, and CI evaluation without requiring NVIDIA GPUs, CUDA runtimes, or external third-party embedding API keys. 

### Decision
1. **EmbeddingProvider Abstraction**: Create a polymorphic `EmbeddingProvider` interface decoupled from specific embedding architectures.
2. **First-Class CPU Sparse Vector Fallback**: Implement `TfidfEmbeddingProvider` using sparse TF-IDF vector representations (NumPy/scikit-learn) with cosine similarity.
   - *Terminology Requirement*: TF-IDF is explicitly documented as a *sparse vector representation*, not a dense embedding.
3. **Reproducibility & Zero GPU Dependency**: The local demo, test suite, and CI pipeline must operate deterministically with zero GPU access, producing identical rankings, similarity scores, and chunk provenance.
4. **Extensibility**: External dense embedding models (e.g. `sentence-transformers`) may be registered as optional providers, but their absence must never break execution.
5. **Index Metadata**: Every index records `provider`, `model_name`, `model_version`, `embedding_dimension`, `created_at`, and `document_index_version`.

### Invariant Link
Enforces **INV-003: CPU-First / Zero-GPU Fallback** & **FM-05: Premature infrastructure complexity**.
