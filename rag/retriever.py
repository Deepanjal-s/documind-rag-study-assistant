"""
Hybrid retriever.

Runs two searches in parallel and merges them with Reciprocal Rank Fusion:

    RRF(d) = sum over each ranking r of  1 / (k + rank_r(d))

* Vector search  -> finds passages with the same *meaning*
* BM25 search    -> finds passages with the same *words*

RRF only looks at rank positions, so the two very different score scales
never need to be calibrated against each other.
"""

from .bm25 import BM25
from .chunker import chunk_pages
from .embeddings import TfidfEmbedder
from .vector_store import VectorStore


class HybridRetriever:
    def __init__(self, embedder, chunk_size: int = 900, overlap: int = 150):
        self.embedder = embedder
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.store = VectorStore()
        self.bm25 = None
        self.chunks = []
        self.fallback_reason = None

    # ---------------- indexing ----------------
    def index(self, pages):
        self.chunks = chunk_pages(pages, self.chunk_size, self.overlap)
        if not self.chunks:
            raise ValueError("No text could be extracted from the uploaded files.")
        texts = [c["text"] for c in self.chunks]
        try:
            vectors = self.embedder.embed_documents(texts)
        except Exception as error:  # API down / quota exceeded -> stay usable offline
            self.fallback_reason = f"{type(error).__name__}: {error}"
            self.embedder = TfidfEmbedder()
            vectors = self.embedder.embed_documents(texts)
        self.store = VectorStore()
        self.store.add(vectors, self.chunks)
        self.bm25 = BM25(texts)
        return len(self.chunks)

    # ---------------- retrieval ----------------
    def retrieve(self, query: str, k: int = 5, rrf_k: int = 60):
        if not self.chunks:
            return []
        pool = max(k * 3, 10)

        query_vector = self.embedder.embed_query(query)
        dense = self.store.search(query_vector, pool)
        sparse = self.bm25.search(query, pool)

        fused, dense_score, sparse_score = {}, {}, {}
        for rank, (i, s) in enumerate(dense):
            fused[i] = fused.get(i, 0) + 1 / (rrf_k + rank + 1)
            dense_score[i] = s
        for rank, (i, s) in enumerate(sparse):
            fused[i] = fused.get(i, 0) + 1 / (rrf_k + rank + 1)
            sparse_score[i] = s

        ranked = sorted(fused, key=lambda i: -fused[i])[:k]
        results = []
        for i in ranked:
            chunk = dict(self.chunks[i])
            chunk.update(
                rrf_score=round(fused[i], 5),
                vector_score=round(dense_score.get(i, 0.0), 4),
                bm25_score=round(sparse_score.get(i, 0.0), 3),
            )
            results.append(chunk)
        return results
