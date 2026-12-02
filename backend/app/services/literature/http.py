import asyncio
import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

DEFAULT_HEADERS = {
    "User-Agent": f"{settings.ncbi_tool}/1.0 (mailto:{settings.ncbi_email})",
    "Accept": "application/json",
}


async def request_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    retries: int = 2,
) -> Any:
    last_error: Exception | None = None
    merged = {**DEFAULT_HEADERS, **(headers or {})}
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params, headers=merged)
            if resp.status_code == 429:
                wait = 1.5 * (attempt + 1)
                logger.warning("Rate limited by %s; retrying in %.1fs", url, wait)
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "")
            if "json" in ctype or resp.text.startswith("{") or resp.text.startswith("["):
                return resp.json()
            return {"_text": resp.text}
        except Exception as exc:
            last_error = exc
            if attempt < retries:
                await asyncio.sleep(0.8 * (attempt + 1))
                continue
            raise
    raise last_error or RuntimeError(f"Request failed: {url}")


async def request_text(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    retries: int = 2,
) -> str:
    last_error: Exception | None = None
    merged = {**DEFAULT_HEADERS, **(headers or {}), "Accept": "application/xml, text/xml, */*"}
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params, headers=merged)
            if resp.status_code == 429:
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.text
        except Exception as exc:
            last_error = exc
            if attempt < retries:
                await asyncio.sleep(0.8 * (attempt + 1))
                continue
            raise
    raise last_error or RuntimeError(f"Request failed: {url}")
