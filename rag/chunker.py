"""
Text chunking.

LLMs and embedding models work best on short, focused passages, so each
page is split into overlapping chunks. We split on natural boundaries
(paragraphs -> sentences -> words) instead of cutting at a fixed
character count, and keep an overlap so that a fact spanning two chunks
is not lost.
"""

import re


def _split_sentences(text: str):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150):
    """
    Greedy sentence packing.

    chunk_size: maximum characters per chunk
    overlap:    characters carried over from the end of the previous chunk
    """
    sentences = _split_sentences(text)
    chunks, current = [], ""

    for sentence in sentences:
        # A single very long "sentence" (e.g. a table row) is hard-split.
        while len(sentence) > chunk_size:
            head, sentence = sentence[:chunk_size], sentence[chunk_size:]
            if current:
                chunks.append(current.strip())
                current = ""
            chunks.append(head.strip())

        if len(current) + len(sentence) + 1 <= chunk_size:
            current += " " + sentence
        else:
            if current.strip():
                chunks.append(current.strip())
            tail = current[-overlap:] if overlap else ""
            # Start the overlap at a word boundary
            tail = tail[tail.find(" ") + 1:] if " " in tail else tail
            current = (tail + " " + sentence).strip()

    if current.strip():
        chunks.append(current.strip())
    return chunks


def chunk_pages(pages, chunk_size: int = 900, overlap: int = 150):
    """Chunk every page and attach metadata (source, page, chunk id)."""
    chunks = []
    for page in pages:
        for piece in chunk_text(page["text"], chunk_size, overlap):
            chunks.append(
                {
                    "id": len(chunks),
                    "source": page["source"],
                    "page": page["page"],
                    "text": piece,
                }
            )
    return chunks
