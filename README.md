# 📚 DocuMind — RAG-based Intelligent Study Assistant

Chat with your notes, textbooks and PDFs. DocuMind answers **only from your documents**, cites the exact file and page for every fact, and turns your material into summaries, quizzes and flashcards.

Built with **Retrieval-Augmented Generation (RAG)**: hybrid search (semantic vectors + BM25 keywords) finds the relevant passages, and **Google Gemini** writes a grounded answer from them.

## ✨ Features

| Feature | What it does |
|---|---|
| 💬 **Chat with documents** | Ask questions in natural language; answers carry `[1]` `[2]` citations to file + page |
| 🔁 **Conversational memory** | Follow-up questions ("explain it simpler") are rewritten into standalone search queries |
| 🎚️ **Answer styles** | Concise · Detailed · Explain like I'm 10 · 5-mark exam answer |
| 📝 **Summaries** | Structured notes: overview, key concepts, points to remember |
| 🧠 **Quiz generator** | MCQs as structured JSON, interactive scoring, explanations and source for each question |
| 🃏 **Flashcards** | Revision cards, exportable to Anki (.csv) |
| 🔍 **Under the Hood** | Live view of chunks, vector / BM25 / fusion scores — explains the pipeline |
| 🛟 **Offline fallback** | No key or API down → TF-IDF retrieval still works and returns the best passages |

## 🧠 How it works

```
            ┌──────────── INDEXING (once per upload) ────────────┐
 PDF/TXT ─► Text extraction ─► Chunking (900 chars, 150 overlap) ─► Embeddings (Gemini, 768-d)
                                                       │                     │
                                                       └─► BM25 index     Vector store (NumPy)

            ┌──────────── QUERY (every question) ────────────────┐
 Question ─► Query rewrite (uses chat history)
          ─► Vector search (meaning)  ┐
          ─► BM25 search (keywords)   ┴─► Reciprocal Rank Fusion ─► top-k passages
          ─► Grounded prompt + passages ─► Gemini LLM ─► Answer with [citations]
```

**Why RAG?** An LLM alone does not know your notes and may *hallucinate*. RAG retrieves the relevant passages first and instructs the model to answer only from them, so answers are accurate, up to date and verifiable.

**Why hybrid search?** Semantic vectors understand meaning ("process stuck forever" ≈ "deadlock") but can miss exact terms like `Belady's anomaly` or formula names. BM25 catches exact words. Reciprocal Rank Fusion (`score = Σ 1/(60 + rank)`) combines both rankings without needing to compare their score scales.

## 🛠️ Tech stack

- **Language:** Python 3.10+
- **UI:** Streamlit
- **LLM:** Google Gemini (`gemini-3.5-flash`, automatic fallback to other models)
- **Embeddings:** `gemini-embedding-001` (offline fallback: scikit-learn TF-IDF)
- **Vector store & BM25:** implemented from scratch with NumPy
- **PDF parsing:** pypdf

## 📂 Project structure

```
documind/
├── app.py                  # Streamlit UI (Chat, Summary, Quiz, Flashcards, Under the Hood)
├── rag/
│   ├── loader.py           # PDF / TXT / MD → pages (+ text cleaning)
│   ├── chunker.py          # sentence-aware chunking with overlap
│   ├── embeddings.py       # Gemini embeddings + TF-IDF fallback
│   ├── vector_store.py     # cosine-similarity vector DB (NumPy)
│   ├── bm25.py             # BM25 keyword ranking (from scratch)
│   ├── retriever.py        # hybrid retrieval + Reciprocal Rank Fusion
│   ├── prompts.py          # all prompt templates (prompt engineering)
│   ├── llm.py              # Gemini wrapper, model fallback, JSON parsing
│   └── pipeline.py         # DocuMind class: ingest, ask, summarise, quiz, flashcards
├── sample_docs/
│   └── operating_systems_notes.md
├── tests/test_pipeline.py  # offline unit tests (fake LLM)
├── requirements.txt
├── .env.example
└── README.md
```

## ⚙️ Setup

```bash
# 1. Create & activate a virtual environment (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your Gemini key  (free: https://aistudio.google.com/apikey)
copy .env.example .env              # macOS/Linux: cp .env.example .env
# then edit .env and paste your key

# 4. Run
streamlit run app.py
```

Open http://localhost:8501, tick **Use the sample notes** (or upload your own PDFs) and click **Build knowledge base**.

Run the tests (no API key needed):

```bash
python -m pytest -q
```

## 🎬 Demo script

1. Build the knowledge base from the sample OS notes.
2. **Chat:** *"What are the four necessary conditions for deadlock?"* → open **Sources** to show the citations.
3. Follow-up: *"How does the Banker's algorithm avoid it?"* → shows query rewriting.
4. Ask something not in the notes: *"Who won the 2011 World Cup?"* → the model refuses instead of hallucinating.
5. **Quiz:** topic *"page replacement"*, 5 questions → submit and show scoring.
6. **Under the Hood:** type *"Belady's anomaly"* in the playground → explain vector vs BM25 vs RRF scores.

## 🔐 Security

API keys live in `.env`, which is git-ignored. Never commit real keys.

## 🚀 Future scope

OCR for scanned PDFs, persistent vector DB (ChromaDB / FAISS), re-ranking with a cross-encoder, multi-language support, voice questions.
