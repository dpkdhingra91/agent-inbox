"""Runtime configuration, read once from the environment.

Every knob has a safe local-mode default so `docker compose up` works with an
empty `.env`. The public profile overrides these via `docker-compose.public.yml`.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


@dataclass(frozen=True)
class Settings:
    # Where the gateway finds the Mailpit store (internal, never public).
    mailpit_url: str = _env("AGENT_INBOX_MAILPIT_URL", "http://mailpit:8025")

    # Outbound provider: "smtp" | "resend" | "console".
    # Local default is "smtp" pointed at Mailpit, so send -> receive round-trips
    # work offline with zero external setup.
    sender: str = _env("AGENT_INBOX_SENDER", "smtp")
    default_from: str = _env("AGENT_INBOX_DEFAULT_FROM", "agent@localhost")

    # SMTP sender (relay for public mode, or mailpit:1025 for local).
    smtp_host: str = _env("AGENT_INBOX_SMTP_HOST", "mailpit")
    smtp_port: int = int(_env("AGENT_INBOX_SMTP_PORT", "1025") or "1025")
    smtp_user: str = _env("AGENT_INBOX_SMTP_USER")
    smtp_password: str = _env("AGENT_INBOX_SMTP_PASSWORD")
    smtp_starttls: bool = _env("AGENT_INBOX_SMTP_STARTTLS", "false").lower() in {"1", "true", "yes"}

    # Resend sender (https://resend.com) — used when AGENT_INBOX_SENDER=resend.
    resend_api_key: str = _env("AGENT_INBOX_RESEND_API_KEY")

    # API auth. Empty key = open (fine for localhost). Set one for public mode.
    api_key: str = _env("AGENT_INBOX_API_KEY")

    # wait() long-poll bounds (seconds).
    wait_poll_interval: float = float(_env("AGENT_INBOX_WAIT_POLL_INTERVAL", "1.0") or "1.0")
    wait_max_timeout: float = float(_env("AGENT_INBOX_WAIT_MAX_TIMEOUT", "300") or "300")


settings = Settings()
