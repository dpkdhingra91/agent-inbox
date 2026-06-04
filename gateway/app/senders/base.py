"""Sender protocol + the uniform result shape.

Mirrors the dispatch pattern in the project this kit was extracted from:
every provider returns the same dict so callers never branch on provider.
"""
from __future__ import annotations

from typing import Protocol

from ..models import SendRequest, SendResult


class Sender(Protocol):
    name: str

    def send(self, req: SendRequest) -> SendResult: ...


def ok(provider: str, message_id: str | None) -> SendResult:
    return SendResult(sent=True, status="SENT", message_id=message_id, provider=provider, error="")


def fail(provider: str, error: str) -> SendResult:
    return SendResult(sent=False, status="FAILED", message_id=None, provider=provider, error=error[:500])
