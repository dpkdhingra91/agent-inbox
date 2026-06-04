"""Agent Inbox gateway — the one clean REST surface an agent talks to.

Fronts an internal Mailpit store (receive) and a pluggable sender (send).
Bearer-token auth; the killer primitive is POST /v1/wait for verification loops.
"""
from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from . import senders
from .config import settings
from .inbox import inbox
from .models import Message, MessageSummary, SendRequest, SendResult, WaitRequest

app = FastAPI(
    title="Agent Inbox",
    version="0.1.0",
    description="A real mailbox for coding agents: catch verification emails and send mail.",
)


async def require_auth(authorization: str = Header(default="")) -> None:
    """Bearer-token gate. No key configured => open (intended for localhost only)."""
    if not settings.api_key:
        return
    expected = f"Bearer {settings.api_key}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.get("/v1/health")
async def health() -> dict:
    return {"status": "ok", "sender": settings.sender, "auth": bool(settings.api_key)}


@app.get("/v1/messages", response_model=list[MessageSummary], dependencies=[Depends(require_auth)])
async def list_messages(
    to: str | None = Query(default=None),
    from_: str | None = Query(default=None, alias="from"),
    subject: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=200),
) -> list[MessageSummary]:
    terms = []
    if to:
        terms.append(f"to:{to}")
    if from_:
        terms.append(f"from:{from_}")
    if subject:
        terms.append(f"subject:{subject}")
    if terms:
        return await inbox.search(" ".join(terms), limit=limit)
    return await inbox.list(limit=limit)


@app.get("/v1/messages/{message_id}", response_model=Message, dependencies=[Depends(require_auth)])
async def get_message(message_id: str) -> Message:
    msg = await inbox.get(message_id)
    if msg is None:
        raise HTTPException(status_code=404, detail="message not found")
    return msg


@app.post("/v1/wait", response_model=Message, dependencies=[Depends(require_auth)])
async def wait_for_message(req: WaitRequest) -> Message:
    msg = await inbox.wait(
        to=req.to,
        from_addr=req.from_,
        subject_contains=req.subject_contains,
        timeout_s=req.timeout_s,
        since=req.since,
    )
    if msg is None:
        raise HTTPException(status_code=408, detail="no matching message before timeout")
    return msg


@app.post("/v1/send", response_model=SendResult, dependencies=[Depends(require_auth)])
async def send_message(req: SendRequest) -> SendResult:
    return senders.send(req)


@app.delete("/v1/messages", dependencies=[Depends(require_auth)])
async def clear_messages() -> dict:
    await inbox.delete()
    return {"cleared": "all"}


@app.delete("/v1/messages/{message_id}", dependencies=[Depends(require_auth)])
async def delete_message(message_id: str) -> dict:
    await inbox.delete(message_id)
    return {"deleted": message_id}
