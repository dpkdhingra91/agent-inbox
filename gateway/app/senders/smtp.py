"""SMTP sender — a relay for public mode, or Mailpit's SMTP for local round-trips."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from email.utils import make_msgid

from ..config import settings
from ..models import SendRequest, SendResult
from .base import fail, ok


class SmtpSender:
    name = "SMTP"

    def send(self, req: SendRequest) -> SendResult:
        msg = EmailMessage()
        msg["From"] = req.from_ or settings.default_from
        msg["To"] = req.to
        msg["Subject"] = req.subject
        if req.reply_to:
            msg["Reply-To"] = req.reply_to
        message_id = make_msgid()
        msg["Message-ID"] = message_id

        if req.html:
            msg.set_content(req.text or "")
            msg.add_alternative(req.html, subtype="html")
        else:
            msg.set_content(req.text or "")

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
                if settings.smtp_starttls:
                    server.starttls()
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            return ok(self.name, message_id)
        except Exception as exc:  # noqa: BLE001 - report any provider error uniformly
            return fail(self.name, str(exc))
