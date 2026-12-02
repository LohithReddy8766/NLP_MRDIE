"""Seed initial papers from PubMed via the ingest API."""
import json
import time
import urllib.request

QUERIES = [
    "diabetes cardiovascular complications",
    "Alzheimer disease biomarkers early detection",
    "lung cancer deep learning detection imaging",
    "COVID-19 immunology treatment outcomes",
    "breast cancer histopathology machine learning",
]

BASE_URL = "http://127.0.0.1:8000"


def ingest(query: str, max_papers: int = 15) -> dict:
    body = json.dumps({"query": query, "max_papers": max_papers}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/api/papers/ingest",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        res = urllib.request.urlopen(req, timeout=120)
        return json.loads(res.read())
    except Exception as exc:
        return {"error": str(exc)}


def main():
    for q in QUERIES:
        print(f"\n==> Ingesting: {q!r}")
        result = ingest(q)
        ingest_data = result.get("ingest", {})
        print(f"    indexed: {ingest_data.get('indexed', '?')}, skipped: {ingest_data.get('skipped', '?')}")
        if "error" in result:
            print(f"    ERROR: {result['error']}")
        time.sleep(1)  # Be polite to the server


if __name__ == "__main__":
    main()
