"""Resend sender (https://resend.com) — call the REST API directly, no SDK dep."""
from __future__ import annotations

import httpx

from ..config import settings
from ..models import SendRequest, SendResult
from .base import fail, ok


class ResendSender:
    name = "RESEND"

    def send(self, req: SendRequest) -> SendResult:
        if not settings.resend_api_key:
            return fail(self.name, "AGENT_INBOX_RESEND_API_KEY not set")
        payload: dict = {
            "from": req.from_ or settings.default_from,
            "to": [req.to],
            "subject": req.subject,
        }
        if req.html:
            payload["html"] = req.html
        if req.text:
            payload["text"] = req.text
        if not req.html and not req.text:
            payload["text"] = ""
        if req.reply_to:
            payload["reply_to"] = req.reply_to
        try:
            r = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json=payload,
                timeout=20.0,
            )
            r.raise_for_status()
            return ok(self.name, r.json().get("id"))
        except httpx.HTTPStatusError as exc:
            return fail(self.name, f"{exc.response.status_code} {exc.response.text}")
        except Exception as exc:  # noqa: BLE001
            return fail(self.name, str(exc))
