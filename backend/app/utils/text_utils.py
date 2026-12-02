import re
import unicodedata


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def normalize_title(title: str) -> str:
    t = normalize_whitespace(title).lower()
    t = re.sub(r"[^\w\s]", "", t)
    return t[:512]


def clean_abstract(text: str | None) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if len(p.strip()) > 20]


def chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    text = normalize_whitespace(text)
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def highlight_terms(snippet: str, query: str, max_len: int = 320) -> str:
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 2]
    s = snippet[:max_len]
    for w in sorted(set(words), key=len, reverse=True):
        s = re.sub(rf"(\b{re.escape(w)}\b)", r"**\1**", s, flags=re.IGNORECASE)
    return s
