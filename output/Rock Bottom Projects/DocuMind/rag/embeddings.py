"""
Embeddings: turning text into vectors.

Two interchangeable embedders share the same interface:

* GeminiEmbedder - dense semantic vectors from Google's
  `gemini-embedding-001` model. "car" and "automobile" end up close.
* TfidfEmbedder  - classic sparse TF-IDF vectors (scikit-learn). Runs fully
  offline, used automatically when no API key is set or the API fails.

Both return L2-normalised numpy arrays so cosine similarity is a dot product.
"""

import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


def _normalise(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


class TfidfEmbedder:
    name = "TF-IDF (offline)"

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self.fitted = False

    def embed_documents(self, texts):
        matrix = self.vectorizer.fit_transform(texts).toarray()
        self.fitted = True
        return _normalise(matrix.astype(np.float32))

    def embed_query(self, text):
        if not self.fitted:
            raise RuntimeError("TF-IDF embedder must index documents first.")
        vector = self.vectorizer.transform([text]).toarray().astype(np.float32)
        return _normalise(vector)[0]


class GeminiEmbedder:
    name = "Gemini gemini-embedding-001 (semantic)"

    def __init__(self, api_key: str, model: str = None, dimensions: int = 768):
        from google import genai  # imported lazily so offline mode needs no SDK

        self.client = genai.Client(api_key=api_key)
        self.model = model or os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
        self.dimensions = dimensions

    def _embed(self, texts, task_type):
        from google.genai import types

        vectors = []
        batch = 90  # API limit is 100 texts per request
        for start in range(0, len(texts), batch):
            result = self.client.models.embed_content(
                model=self.model,
                contents=texts[start:start + batch],
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=self.dimensions,
                ),
            )
            vectors.extend(e.values for e in result.embeddings)
        return _normalise(np.array(vectors, dtype=np.float32))

    def embed_documents(self, texts):
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text):
        return self._embed([text], "RETRIEVAL_QUERY")[0]


def get_embedder(api_key: str | None, prefer_semantic: bool = True):
    """Pick the best available embedder."""
    if api_key and prefer_semantic:
        return GeminiEmbedder(api_key)
    return TfidfEmbedder()
