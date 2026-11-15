"""
DocuMind — RAG-based Study Assistant
Run:  streamlit run app.py
"""

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from rag import DocuMind
from rag.llm import LLMError
from rag.loader import SUPPORTED_TYPES

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

st.set_page_config(page_title="DocuMind — RAG Study Assistant", page_icon="📚", layout="wide")

st.markdown(
    """
    <style>
    .hero {padding: 1.2rem 1.5rem; border-radius: 14px;
           background: linear-gradient(120deg, #1e3a8a 0%, #6d28d9 100%); color: white;}
    .hero h1 {margin: 0; font-size: 2rem; color: white;}
    .hero p {margin: .3rem 0 0; opacity: .9;}
    .src {font-size: .85rem; padding: .6rem .8rem; border-left: 3px solid #6d28d9;
          background: rgba(109,40,217,.06); border-radius: 6px; margin-bottom: .5rem;}
    .pill {display:inline-block; padding:2px 8px; border-radius:999px; font-size:.75rem;
           background:#ede9fe; color:#4c1d95; margin-right:4px;}
    </style>
    <div class="hero">
      <h1>📚 DocuMind</h1>
      <p>Chat with your notes & textbooks — answers grounded in your documents, with citations.
      Powered by Retrieval-Augmented Generation (RAG) + Google Gemini.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.write("")

# --------------------------------------------------------------------------
# Sidebar: settings + upload
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.text_input(
        "Gemini API key",
        value=os.getenv("GEMINI_API_KEY", ""),
        type="password",
        help="Free key from https://aistudio.google.com/apikey . Without a key the app runs in "
             "offline mode (retrieval only).",
    )
    model = st.selectbox(
        "LLM model",
        ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite", "gemini-2.5-pro"],
        help="If a model is unavailable the app automatically falls back to the next one.",
    )
    with st.expander("Advanced RAG settings"):
        chunk_size = st.slider("Chunk size (characters)", 300, 2000, 900, 100)
        overlap = st.slider("Chunk overlap", 0, 400, 150, 25)
        top_k = st.slider("Passages retrieved (top-k)", 2, 10, 5)
        semantic = st.checkbox("Use semantic embeddings (Gemini)", value=True,
                               help="Unchecked = offline TF-IDF vectors.")

    st.divider()
    st.header("📄 Documents")
    uploads = st.file_uploader("Upload PDF / TXT / MD", type=SUPPORTED_TYPES, accept_multiple_files=True)
    use_sample = st.checkbox("Use the sample notes (Operating Systems)", value=not uploads)

    if st.button("🔨 Build knowledge base", type="primary", width="stretch"):
        files = [(f.name, f.getvalue()) for f in uploads or []]
        if use_sample:
            for p in sorted((BASE_DIR / "sample_docs").glob("*")):
                if p.suffix.lstrip(".") in SUPPORTED_TYPES:
                    files.append((p.name, p.read_bytes()))
        if not files:
            st.error("Upload at least one file or tick the sample notes.")
        else:
            with st.spinner("Reading → chunking → embedding → indexing…"):
                try:
                    engine = DocuMind(api_key or None, model, chunk_size, overlap, semantic)
                    stats = engine.add_files(files)
                    st.session_state.engine = engine
                    st.session_state.messages = []
                    st.session_state.pop("quiz", None)
                    st.success(f"Indexed {stats['chunks']} chunks from {stats['files']} file(s).")
                    if stats["fallback_reason"]:
                        st.warning("Gemini embeddings failed, switched to offline TF-IDF.")
                except Exception as error:
                    st.error(f"Indexing failed: {error}")

    engine = st.session_state.get("engine")
    if engine:
        st.caption(
            f"✅ {engine.stats['files']} file(s) · {engine.stats['pages']} pages · "
            f"{engine.stats['chunks']} chunks\n\nMode: "
            + ("🟢 Online (Gemini)" if engine.online else "🟡 Offline (retrieval only)")
        )

engine = st.session_state.get("engine")
if not engine:
    st.info("👈 Add your Gemini API key, upload documents (or tick the sample notes), then click "
            "**Build knowledge base**.")
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown("#### 💬 Ask\nQuestions answered only from your files, with [citations].")
    c2.markdown("#### 📝 Summarise\nStructured notes: overview, key concepts, must-remember points.")
    c3.markdown("#### 🧠 Quiz\nAuto-generated MCQs with instant scoring and explanations.")
    c4.markdown("#### 🔍 Under the hood\nSee chunks, scores and how retrieval works.")
    st.stop()

sources = ["All documents"] + sorted({p["source"] for p in engine.pages})
tab_chat, tab_sum, tab_quiz, tab_cards, tab_debug = st.tabs(
    ["💬 Chat", "📝 Summary", "🧠 Quiz", "🃏 Flashcards", "🔍 Under the Hood"]
)


def render_sources(chunks):
    for n, c in enumerate(chunks, start=1):
        preview = c["text"][:350] + ("…" if len(c["text"]) > 350 else "")
        st.markdown(
            f"<div class='src'><b>[{n}] {c['source']} — page {c['page']}</b><br>"
            f"<span class='pill'>RRF {c['rrf_score']}</span>"
            f"<span class='pill'>vector {c['vector_score']}</span>"
            f"<span class='pill'>BM25 {c['bm25_score']}</span><br>{preview}</div>",
            unsafe_allow_html=True,
        )


# --------------------------------------------------------------------------
# Chat
# --------------------------------------------------------------------------
with tab_chat:
    style = st.radio("Answer style", ["Concise", "Detailed", "Explain like I'm 10", "Exam answer"],
                     index=1, horizontal=True)
    messages = st.session_state.setdefault("messages", [])

    if not messages:
        st.caption("Try: *What is a deadlock and what are its four necessary conditions?* · "
                   "*Compare paging and segmentation* · *Explain Round Robin like I'm 10*")

    for m in messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("sources"):
                with st.expander(f"📎 Sources ({len(m['sources'])})"):
                    render_sources(m["sources"])

    question = st.chat_input("Ask anything about your documents…")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Retrieving passages and generating answer…"):
                try:
                    history = [{"role": m["role"], "content": m["content"]} for m in messages]
                    result = engine.ask(question, history=history, k=top_k, style=style)
                    answer = result["answer"]
                except LLMError as error:
                    result, answer = {"sources": []}, f"⚠️ {error}"
            st.markdown(answer)
            if result.get("query") and result["query"] != question:
                st.caption(f"🔁 Search query rewritten as: *{result['query']}*")
            if result.get("sources"):
                with st.expander(f"📎 Sources ({len(result['sources'])})"):
                    render_sources(result["sources"])
        messages.append({"role": "user", "content": question})
        messages.append({"role": "assistant", "content": answer, "sources": result.get("sources")})

    if messages and st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.rerun()

# --------------------------------------------------------------------------
# Summary
# --------------------------------------------------------------------------
with tab_sum:
    c1, c2 = st.columns([3, 1])
    doc = c1.selectbox("Document", sources, key="sum_doc")
    length = c2.selectbox("Length", ["Short", "Medium", "Long"], index=1)
    if st.button("📝 Generate summary", type="primary"):
        with st.spinner("Summarising…"):
            try:
                st.session_state.summary = engine.summarize(doc, length)
            except LLMError as error:
                st.error(str(error))
    if st.session_state.get("summary"):
        st.markdown(st.session_state.summary)
        st.download_button("⬇️ Download summary (.md)", st.session_state.summary,
                           file_name="summary.md")

# --------------------------------------------------------------------------
# Quiz
# --------------------------------------------------------------------------
with tab_quiz:
    c1, c2, c3 = st.columns([2, 1, 1])
    topic = c1.text_input("Topic (optional)", placeholder="e.g. CPU scheduling — leave empty for whole document")
    n_q = c2.number_input("Questions", 3, 15, 5)
    diff = c3.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    if st.button("🧠 Generate quiz", type="primary"):
        with st.spinner("Writing questions…"):
            try:
                st.session_state.quiz = engine.quiz(None, int(n_q), diff, topic or None)
                st.session_state.quiz_submitted = False
            except (LLMError, ValueError) as error:
                st.error(str(error))

    quiz = st.session_state.get("quiz")
    if quiz:
        with st.form("quiz_form"):
            picks = []
            for i, q in enumerate(quiz):
                st.markdown(f"**Q{i + 1}. {q['question']}**")
                picks.append(st.radio("Choose", q["options"], index=None, key=f"q{i}",
                                      label_visibility="collapsed"))
            submitted = st.form_submit_button("✅ Submit answers")
        if submitted:
            score = 0
            for i, (q, pick) in enumerate(zip(quiz, picks)):
                correct = q["options"][q["answer_index"]]
                if pick == correct:
                    score += 1
                    st.success(f"Q{i + 1}: Correct — {correct}")
                else:
                    st.error(f"Q{i + 1}: {'Not answered' if pick is None else 'Wrong'} — "
                             f"correct answer: {correct}")
                st.caption(f"💡 {q.get('explanation', '')}  ·  📎 {q.get('source_ref', '')}")
            pct = score / len(quiz)
            st.metric("Score", f"{score}/{len(quiz)}", f"{pct:.0%}")
            if pct == 1:
                st.balloons()

# --------------------------------------------------------------------------
# Flashcards
# --------------------------------------------------------------------------
with tab_cards:
    c1, c2 = st.columns([3, 1])
    doc_c = c1.selectbox("Document", sources, key="card_doc")
    n_c = c2.number_input("Cards", 4, 20, 8)
    if st.button("🃏 Generate flashcards", type="primary"):
        with st.spinner("Creating cards…"):
            try:
                st.session_state.cards = engine.flashcards(doc_c, int(n_c))
            except (LLMError, ValueError) as error:
                st.error(str(error))
    cards = st.session_state.get("cards", [])
    cols = st.columns(2)
    for i, card in enumerate(cards):
        with cols[i % 2].expander(f"🃏 {card['front']}"):
            st.write(card["back"])
    if cards:
        csv = "\n".join(f"\"{c['front']}\",\"{c['back']}\"" for c in cards)
        st.download_button("⬇️ Export for Anki (.csv)", csv, file_name="flashcards.csv")

# --------------------------------------------------------------------------
# Under the hood
# --------------------------------------------------------------------------
with tab_debug:
    s = engine.stats
    m = st.columns(5)
    m[0].metric("Files", s["files"])
    m[1].metric("Pages", s["pages"])
    m[2].metric("Chunks", s["chunks"])
    m[3].metric("Vector dims", s["dimensions"])
    m[4].metric("Index time", f"{s['index_seconds']}s")
    st.caption(f"Embedding model: **{s['embedder']}**")
    if s.get("fallback_reason"):
        st.caption(f"Fallback reason: {s['fallback_reason']}")

    st.markdown(
        """
        **Pipeline**
        ```
        PDF/TXT ─► Text extraction ─► Chunking (size + overlap) ─► Embeddings ─► Vector store
                                                                   └──► BM25 keyword index
        Question ─► Query rewrite (chat history) ─► Vector search ┐
                                                   BM25 search   ┴► Reciprocal Rank Fusion ─► top-k
        top-k passages + grounding prompt ─► Gemini LLM ─► answer with [citations]
        ```
        """
    )
    st.subheader("🔬 Retrieval playground")
    probe = st.text_input("Type a query to see exactly which chunks are retrieved and why")
    if probe:
        render_sources(engine.retriever.retrieve(probe, k=top_k))

    st.subheader("🧩 Browse chunks")
    idx = st.number_input("Chunk id", 0, max(len(engine.retriever.chunks) - 1, 0), 0)
    chunk = engine.retriever.chunks[int(idx)]
    st.caption(f"{chunk['source']} — page {chunk['page']} — {len(chunk['text'])} chars")
    st.code(chunk["text"], language=None)
