"""
Document loading.

Reads PDF, TXT and Markdown files and returns a list of "pages".
Each page keeps its source file name and page number so that the
final answer can cite exactly where the information came from.
"""

import io
import re
from pathlib import Path

from pypdf import PdfReader


SUPPORTED_TYPES = ["pdf", "txt", "md"]


def clean_text(text: str) -> str:
    """Fix common PDF extraction artefacts (hyphenation, extra spaces)."""
    text = text.replace("\x00", " ")
    # Join words broken across lines: "informa-\ntion" -> "information"
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    # Collapse runs of spaces / tabs
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse 3+ newlines into a paragraph break
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_pdf(data: bytes, source: str):
    reader = PdfReader(io.BytesIO(data))
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            pages.append({"source": source, "page": number, "text": text})
    return pages


def load_text(data: bytes, source: str):
    text = clean_text(data.decode("utf-8", errors="ignore"))
    if not text:
        return []
    # Text files have no real pages; treat every ~3000 characters as a "page"
    # so citations still point to a meaningful location.
    pages, size = [], 3000
    paragraphs = text.split("\n\n")
    buffer, number = "", 1
    for paragraph in paragraphs:
        if len(buffer) + len(paragraph) > size and buffer:
            pages.append({"source": source, "page": number, "text": buffer.strip()})
            buffer, number = "", number + 1
        buffer += paragraph + "\n\n"
    if buffer.strip():
        pages.append({"source": source, "page": number, "text": buffer.strip()})
    return pages


def load_document(data: bytes, filename: str):
    """Dispatch on file extension. Returns a list of page dicts."""
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix == "pdf":
        return load_pdf(data, filename)
    if suffix in ("txt", "md"):
        return load_text(data, filename)
    raise ValueError(f"Unsupported file type: .{suffix}")


def load_path(path: str):
    """Convenience helper for scripts/tests: load a file from disk."""
    p = Path(path)
    return load_document(p.read_bytes(), p.name)
