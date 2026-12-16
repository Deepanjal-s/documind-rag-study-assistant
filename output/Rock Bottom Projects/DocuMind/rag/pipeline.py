"""
End-to-end RAG pipeline: ties loader -> chunker -> embeddings -> hybrid
retriever -> prompt -> LLM together.

    Documents ──► Chunks ──► Embeddings ──► Vector store + BM25
                                                   │
    Question ──► (rewrite) ──► Hybrid retrieval ───┘
                                     │
                         Top-k chunks + prompt ──► Gemini ──► Cited answer
"""

from __future__ import annotations

import random
import time

from . import prompts
from .embeddings import get_embedder
from .llm import GeminiLLM, LLMError
from .loader import load_document
from .retriever import HybridRetriever


class DocuMind:
    def __init__(self, api_key: str | None = None, model: str | None = None,
                 chunk_size: int = 900, overlap: int = 150, semantic: bool = True):
        self.api_key = api_key
        self.llm = GeminiLLM(api_key, model) if api_key else None
        self.retriever = HybridRetriever(get_embedder(api_key, semantic), chunk_size, overlap)
        self.pages = []
        self.stats = {}

    @property
    def online(self) -> bool:
        return self.llm is not None

    # ---------------- ingestion ----------------
    def add_files(self, files):
        """files: list of (filename, bytes)"""
        start = time.time()
        for name, data in files:
            self.pages.extend(load_document(data, name))
        n_chunks = self.retriever.index(self.pages)
        self.stats = {
            "files": len({p["source"] for p in self.pages}),
            "pages": len(self.pages),
            "chunks": n_chunks,
            "characters": sum(len(p["text"]) for p in self.pages),
            "embedder": self.retriever.embedder.name,
            "dimensions": self.retriever.store.dimension,
            "index_seconds": round(time.time() - start, 2),
            "fallback_reason": self.retriever.fallback_reason,
        }
        return self.stats

    # ---------------- Q&A ----------------
    def ask(self, question: str, history=None, k: int = 5, style: str = "Detailed"):
        search_query = question
        if history and self.online:
            try:
                search_query = self.llm.generate(
                    prompts.condense_prompt(history, question), temperature=0
                ).strip().strip('"')
            except LLMError:
                search_query = question

        chunks = self.retriever.retrieve(search_query, k=k)
        if not chunks:
            return {"answer": "Please upload a document first.", "sources": [], "query": search_query}

        if not self.online:
            # Offline mode: extractive answer = best matching passages
            best = chunks[0]
            answer = (
                "**Offline mode (no API key)** — showing the most relevant passage "
                f"instead of a generated answer:\n\n> {best['text']}\n\n[1]"
            )
            return {"answer": answer, "sources": chunks, "query": search_query, "model": "none"}

        answer = self.llm.generate(
            prompts.answer_prompt(question, chunks, style), system=prompts.SYSTEM_PROMPT
        )
        return {"answer": answer, "sources": chunks, "query": search_query,
                "model": self.llm.last_model_used}

    # ---------------- study tools ----------------
    def _sample_chunks(self, source: str | None = None, max_chunks: int = 24):
        """Pick chunks spread evenly through the document(s)."""
        chunks = [c for c in self.retriever.chunks if source in (None, "All documents", c["source"])]
        if len(chunks) <= max_chunks:
            return chunks
        step = len(chunks) / max_chunks
        return [chunks[int(i * step)] for i in range(max_chunks)]

    def _require_llm(self):
        if not self.online:
            raise LLMError("This feature needs a Gemini API key. Add it in the sidebar.")

    def summarize(self, source=None, length="Medium"):
        self._require_llm()
        return self.llm.generate(prompts.summary_prompt(self._sample_chunks(source), length))

    def quiz(self, source=None, n_questions=5, difficulty="Medium", topic: str | None = None):
        self._require_llm()
        if topic:
            chunks = self.retriever.retrieve(topic, k=8)
        else:
            chunks = self._sample_chunks(source, 16)
            random.shuffle(chunks)
        data = self.llm.generate_json(prompts.quiz_prompt(chunks, n_questions, difficulty))
        questions = []
        for q in data.get("questions", []):
            opts = q.get("options", [])
            idx = q.get("answer_index", -1)
            if len(opts) == 4 and isinstance(idx, int) and 0 <= idx < 4:
                src = q.get("source")
                if isinstance(src, int) and 1 <= src <= len(chunks):
                    q["source_ref"] = f"{chunks[src - 1]['source']}, p.{chunks[src - 1]['page']}"
                questions.append(q)
        if not questions:
            raise LLMError("The model returned no valid questions. Try again.")
        return questions

    def flashcards(self, source=None, n_cards=8):
        self._require_llm()
        data = self.llm.generate_json(prompts.flashcard_prompt(self._sample_chunks(source, 16), n_cards))
        return [c for c in data.get("cards", []) if c.get("front") and c.get("back")]
