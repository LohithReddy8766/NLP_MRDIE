import hashlib
import re
import uuid


def paper_id_from_pmid(pmid: str) -> str:
    return f"pmid-{pmid}"


def paper_id_from_doi(doi: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]", "-", doi.lower())[:80]
    return f"doi-{slug}"


def paper_id_fallback(title: str) -> str:
    h = hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]
    return f"hash-{h}"


def make_entity_id(entity_type: str, name: str) -> str:
    key = f"{entity_type}:{name.lower().strip()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
