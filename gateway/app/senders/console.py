"""Console sender — logs the message instead of delivering it.

Useful for CI/dev where you only want to assert that a send was *attempted*,
or when you have no relay configured. Never touches the network.
"""
from __future__ import annotations

import logging
from email.utils import make_msgid

from ..config import settings
from ..models import SendRequest, SendResult
from .base import ok

logger = logging.getLogger("agent_inbox.console_sender")


class ConsoleSender:
    name = "CONSOLE"

    def send(self, req: SendRequest) -> SendResult:
        logger.info(
            "[console-send] from=%s to=%s subject=%r",
            req.from_ or settings.default_from,
            req.to,
            req.subject,
        )
        return ok(self.name, make_msgid())
