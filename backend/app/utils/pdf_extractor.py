from __future__ import annotations

import io
import logging
import re
import zlib
from typing import Any

logger = logging.getLogger(__name__)


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract plain text from PDF bytes using available libraries or pure-Python fallback."""
    if not pdf_bytes or not pdf_bytes.startswith(b"%PDF"):
        return ""

    # Strategy 1: pypdf if installed
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        pages_text: list[str] = []
        for p in reader.pages:
            txt = p.extract_text() or ""
            if txt.strip():
                pages_text.append(txt)
        if pages_text:
            return "\n\n".join(pages_text)
    except ImportError:
        pass
    except Exception as exc:
        logger.debug("pypdf extraction failed: %s", exc)

    # Strategy 2: PyMuPDF (fitz) if installed
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages_text = [page.get_text() for page in doc if page.get_text().strip()]
        if pages_text:
            return "\n\n".join(pages_text)
    except ImportError:
        pass
    except Exception as exc:
        logger.debug("fitz extraction failed: %s", exc)

    # Strategy 3: Built-in pure-Python text stream decompression fallback
    try:
        return _pure_python_pdf_stream_extractor(pdf_bytes)
    except Exception as exc:
        logger.warning("Pure-Python PDF text extraction encountered error: %s", exc)
        return ""


def _pure_python_pdf_stream_extractor(pdf_bytes: bytes) -> str:
    """Extract text from decompressed FlateDecode / ASCII streams in PDF."""
    stream_pattern = re.compile(b"stream[\r\n]+(.*?)[\r\n]+endstream", re.DOTALL)
    extracted_fragments: list[str] = []

    for match in stream_pattern.finditer(pdf_bytes):
        raw_stream = match.group(1)
        decompressed: bytes | None = None

        # Try standard zlib decompression
        try:
            decompressed = zlib.decompress(raw_stream)
        except Exception:
            try:
                # Some PDFs use raw deflate without zlib header (-15 window bits)
                decompressed = zlib.decompress(raw_stream, -15)
            except Exception:
                # Might already be uncompressed plain text stream
                if b"BT" in raw_stream and b"ET" in raw_stream:
                    decompressed = raw_stream

        if not decompressed:
            continue

        text_chunk = _parse_pdf_text_operators(decompressed)
        if text_chunk.strip():
            extracted_fragments.append(text_chunk.strip())

    cleaned = "\n\n".join(extracted_fragments)
    return re.sub(r"[ \t]+", " ", cleaned).strip()


def _parse_pdf_text_operators(stream_bytes: bytes) -> str:
    """Parse text from BT ... ET operator blocks in a decompressed content stream."""
    try:
        text = stream_bytes.decode("latin-1", errors="ignore")
    except Exception:
        return ""

    bt_blocks = re.findall(r"BT(.*?)ET", text, re.DOTALL)
    lines: list[str] = []

    for block in bt_blocks:
        # Match (string) Tj or ' or "
        tj_matches = re.findall(r"\((.*?)\)\s*(?:Tj|'|\")", block)
        if tj_matches:
            line = "".join(_decode_pdf_literal_string(s) for s in tj_matches)
            if line.strip():
                lines.append(line.strip())

        # Match [(str1) kern (str2)] TJ
        tj_arrays = re.findall(r"\[(.*?)\]\s*TJ", block, re.DOTALL)
        for arr in tj_arrays:
            parts = re.findall(r"\((.*?)\)", arr)
            line = "".join(_decode_pdf_literal_string(p) for p in parts)
            if line.strip():
                lines.append(line.strip())

    return " ".join(lines)


def _decode_pdf_literal_string(s: str) -> str:
    """Decode basic PDF octal escapes and standard escape sequences."""
    s = s.replace(r"\n", "\n").replace(r"\r", "\r").replace(r"\t", "\t")
    s = s.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
    # Replace octal escapes \ddd
    def _oct_sub(m: re.Match[str]) -> str:
        try:
            return chr(int(m.group(1), 8))
        except Exception:
            return m.group(0)

    s = re.sub(r"\\([0-7]{1,3})", _oct_sub, s)
    return s

