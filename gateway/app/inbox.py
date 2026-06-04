"""Read side: a thin, normalizing client over the internal Mailpit store.

Mailpit is the receive+store engine (battle-tested MIME parsing). This module
is the only place that knows Mailpit's wire shape — everything above it speaks
the stable contract in models.py.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import httpx

from .config import settings
from .models import Address, Attachment, Message, MessageSummary


def _addr(raw: dict | None) -> Address:
    raw = raw or {}
    return Address(name=raw.get("Name", "") or "", address=raw.get("Address", "") or "")


def _addrs(raw: list | None) -> list[Address]:
    return [_addr(a) for a in (raw or [])]


def _attachments(raw: list | None) -> list[Attachment]:
    out = []
    for a in raw or []:
        out.append(
            Attachment(
                filename=a.get("FileName", "") or "",
                content_type=a.get("ContentType", "") or "",
                size=int(a.get("Size", 0) or 0),
            )
        )
    return out


def _parse_dt(raw: str | None) -> datetime:
    """Parse Mailpit's RFC3339 timestamp into an aware UTC datetime."""
    if not raw:
        return datetime.fromtimestamp(0, tz=timezone.utc)
    txt = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(txt)
    except ValueError:
        return datetime.fromtimestamp(0, tz=timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _to_summary(m: dict) -> MessageSummary:
    return MessageSummary(
        id=str(m.get("ID", "")),
        **{"from": _addr(m.get("From"))},
        to=_addrs(m.get("To")),
        subject=m.get("Subject", "") or "",
        date=(m.get("Created") or m.get("Date") or ""),
        snippet=m.get("Snippet", "") or "",
        attachments=_attachments(m.get("Attachments")),
    )


def _to_message(m: dict) -> Message:
    return Message(
        id=str(m.get("ID", "")),
        **{"from": _addr(m.get("From"))},
        to=_addrs(m.get("To")),
        subject=m.get("Subject", "") or "",
        date=(m.get("Date") or m.get("Created") or ""),
        snippet=m.get("Snippet", "") or "",
        text=m.get("Text", "") or "",
        html=m.get("HTML", "") or "",
        attachments=_attachments(m.get("Attachments")),
    )


class Inbox:
    def __init__(self, base_url: str | None = None) -> None:
        self.base = (base_url or settings.mailpit_url).rstrip("/")

    async def _get(self, client: httpx.AsyncClient, path: str, **params) -> dict:
        r = await client.get(f"{self.base}{path}", params=params or None, timeout=15.0)
        r.raise_for_status()
        return r.json()

    async def list(self, limit: int = 25) -> list[MessageSummary]:
        async with httpx.AsyncClient() as client:
            data = await self._get(client, "/api/v1/messages", limit=limit)
        return [_to_summary(m) for m in data.get("messages", [])]

    async def search(self, query: str, limit: int = 25) -> list[MessageSummary]:
        async with httpx.AsyncClient() as client:
            data = await self._get(client, "/api/v1/search", query=query, limit=limit)
        return [_to_summary(m) for m in data.get("messages", [])]

    async def get(self, message_id: str) -> Message | None:
        async with httpx.AsyncClient() as client:
            try:
                r = await client.get(f"{self.base}/api/v1/message/{message_id}", timeout=15.0)
                r.raise_for_status()
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    return None
                raise
        return _to_message(r.json())

    async def delete(self, message_id: str | None = None) -> None:
        body = {"IDs": [message_id]} if message_id else {}
        async with httpx.AsyncClient() as client:
            r = await client.request(
                "DELETE", f"{self.base}/api/v1/messages", json=body, timeout=15.0
            )
            r.raise_for_status()

    async def wait(
        self,
        *,
        to: str | None = None,
        from_addr: str | None = None,
        subject_contains: str | None = None,
        timeout_s: float = 60.0,
        since: str | None = None,
    ) -> Message | None:
        """Block until a message matching the filters arrives, or timeout.

        Matches the oldest message satisfying all given filters. By default
        there is no time gate (the common case is a unique-per-attempt address,
        so any match IS the message you want). Pass `since` (ISO8601) only when
        reusing an address, to skip mail older than that point.

        Server-side search narrows the candidate set; the filters are then
        re-checked client-side so search tokenization can't cause a false match.
        """
        timeout_s = max(0.0, min(timeout_s, settings.wait_max_timeout))
        deadline = asyncio.get_event_loop().time() + timeout_s
        gate = _parse_dt(since) if since else None

        terms = []
        if to:
            terms.append(f"to:{to}")
        if from_addr:
            terms.append(f"from:{from_addr}")
        query = " ".join(terms)
        to_l = (to or "").lower()
        from_l = (from_addr or "").lower()
        needle = (subject_contains or "").lower()

        while True:
            results = await self.search(query, limit=50) if query else await self.list(limit=50)
            # Mailpit returns newest first; scan oldest-to-newest so codes are
            # consumed in arrival order across repeated waits.
            for s in reversed(results):
                if gate and _parse_dt(s.date) < gate:
                    continue
                if to_l and not any(to_l in a.address.lower() for a in s.to):
                    continue
                if from_l and from_l not in s.from_.address.lower():
                    continue
                if needle and needle not in s.subject.lower():
                    continue
                return await self.get(s.id)
            if asyncio.get_event_loop().time() >= deadline:
                return None
            await asyncio.sleep(settings.wait_poll_interval)


inbox = Inbox()
