"""Sender dispatch — pick the provider named by AGENT_INBOX_SENDER."""
from __future__ import annotations

from ..config import settings
from ..models import SendRequest, SendResult
from .console import ConsoleSender
from .resend import ResendSender
from .smtp import SmtpSender

_REGISTRY = {
    "smtp": SmtpSender,
    "resend": ResendSender,
    "console": ConsoleSender,
}


def get_sender():
    cls = _REGISTRY.get(settings.sender.lower(), SmtpSender)
    return cls()


def send(req: SendRequest) -> SendResult:
    return get_sender().send(req)


__all__ = ["send", "get_sender", "SendRequest", "SendResult"]
