"""Request/response shapes — the stable public contract.

These are intentionally decoupled from Mailpit's PascalCase JSON so the
storage engine can be swapped later without breaking the API.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class Address(BaseModel):
    name: str = ""
    address: str = ""


class Attachment(BaseModel):
    filename: str = ""
    content_type: str = ""
    size: int = 0


class MessageSummary(BaseModel):
    id: str
    from_: Address = Field(alias="from")
    to: list[Address] = []
    subject: str = ""
    date: str = ""
    snippet: str = ""
    attachments: list[Attachment] = []

    model_config = {"populate_by_name": True}


class Message(MessageSummary):
    text: str = ""
    html: str = ""


class SendRequest(BaseModel):
    to: str
    subject: str
    text: Optional[str] = None
    html: Optional[str] = None
    from_: Optional[str] = Field(default=None, alias="from")
    reply_to: Optional[str] = None

    model_config = {"populate_by_name": True}


class SendResult(BaseModel):
    sent: bool
    status: str  # "SENT" | "FAILED"
    message_id: Optional[str] = None
    provider: str = ""
    error: str = ""


class WaitRequest(BaseModel):
    to: Optional[str] = None
    from_: Optional[str] = Field(default=None, alias="from")
    subject_contains: Optional[str] = None
    timeout_s: float = 60.0
    # Optional ISO8601 lower bound. Only needed when REUSING an address across
    # runs (to skip a previous run's mail). Unique-per-attempt addresses don't
    # need it. Capture this BEFORE you trigger the email.
    since: Optional[str] = None

    model_config = {"populate_by_name": True}
