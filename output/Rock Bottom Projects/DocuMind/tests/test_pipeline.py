"""
Run:  python -m pytest -q      (or)   python tests/test_pipeline.py
Tests work fully offline — the LLM is replaced by a fake.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rag import DocuMind  # noqa: E402
from rag.bm25 import BM25  # noqa: E402
from rag.chunker import chunk_text  # noqa: E402
from rag.llm import parse_json  # noqa: E402

SAMPLE = ROOT / "sample_docs" / "operating_systems_notes.md"


def build():
    engine = DocuMind(api_key=None)
    engine.add_files([(SAMPLE.name, SAMPLE.read_bytes())])
    return engine


def test_chunking_respects_size_and_overlap():
    text = " ".join(f"Sentence number {i} talks about scheduling." for i in range(200))
    chunks = chunk_text(text, chunk_size=300, overlap=60)
    assert len(chunks) > 5
    assert all(len(c) <= 300 for c in chunks)
    # overlap: end of chunk 0 reappears at start of chunk 1
    assert chunks[0].split()[-1] in chunks[1]


def test_bm25_ranks_exact_term_first():
    bm = BM25(["the cat sat", "deadlock needs circular wait", "paging uses frames"])
    assert bm.search("circular wait")[0][0] == 1


def test_retrieval_finds_relevant_section():
    engine = build()
    hits = engine.retriever.retrieve("four necessary conditions for deadlock", k=3)
    assert any("Circular wait" in h["text"] for h in hits)
    hits = engine.retriever.retrieve("Belady's anomaly", k=3)
    assert "Belady" in hits[0]["text"]


def test_offline_answer_has_sources():
    engine = build()
    result = engine.ask("What is thrashing?")
    assert "Offline mode" in result["answer"]
    assert result["sources"]


class FakeLLM:
    last_model_used = "fake"

    def generate(self, prompt, system=None, json_mode=False, temperature=None):
        return "A deadlock needs four conditions [1]."

    def generate_json(self, prompt, system=None):
        return {"questions": [
            {"question": "Which is NOT a Coffman condition?",
             "options": ["Mutual exclusion", "Hold and wait", "Preemption", "Circular wait"],
             "answer_index": 2, "explanation": "No preemption is the condition.", "source": 1},
            {"question": "bad", "options": ["a", "b"], "answer_index": 0},  # invalid -> dropped
        ]}


def test_online_flow_with_fake_llm():
    engine = build()
    engine.llm = FakeLLM()
    assert "[1]" in engine.ask("What is a deadlock?")["answer"]
    quiz = engine.quiz(n_questions=2)
    assert len(quiz) == 1 and quiz[0]["source_ref"]


def test_parse_json_handles_code_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('Here you go: {"b": 2} thanks') == {"b": 2}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
    e = build()
    print(json.dumps(e.stats, indent=2))
