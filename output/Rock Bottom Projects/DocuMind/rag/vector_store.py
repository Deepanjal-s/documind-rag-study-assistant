"""
A minimal in-memory vector database written from scratch with NumPy.

Production systems use FAISS / Chroma / Pinecone, but they all do the same
core job shown here: store vectors, then return the k vectors with the
highest cosine similarity to a query vector.
"""

import numpy as np


class VectorStore:
    def __init__(self):
        self.vectors = None   # shape: (num_chunks, dim)
        self.chunks = []      # metadata, same order as vectors

    def add(self, vectors: np.ndarray, chunks):
        self.vectors = vectors if self.vectors is None else np.vstack([self.vectors, vectors])
        self.chunks.extend(chunks)

    def __len__(self):
        return len(self.chunks)

    @property
    def dimension(self):
        return 0 if self.vectors is None else self.vectors.shape[1]

    def search(self, query_vector: np.ndarray, k: int = 5):
        """Cosine similarity search (vectors are pre-normalised => dot product)."""
        if self.vectors is None or not len(self.chunks):
            return []
        scores = self.vectors @ query_vector
        top = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in top]
