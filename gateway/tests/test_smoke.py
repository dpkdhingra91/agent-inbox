"""Unit tests that need no running Mailpit. The live round-trip is scripts/smoke.sh."""
from datetime import datetime, timezone

from app.inbox import _parse_dt, _to_message, _to_summary
from app.models import SendRequest
from app.senders.console import ConsoleSender

MAILPIT_MSG = {
    "ID": "abc123",
    "From": {"Name": "Acme", "Address": "no-reply@acme.test"},
    "To": [{"Name": "", "Address": "signup-7@inbox.example"}],
    "Subject": "Your code is 481920",
    "Created": "2026-06-04T10:00:00Z",
    "Date": "2026-06-04T10:00:00Z",
    "Snippet": "Use code 481920 to verify.",
    "Text": "Use code 481920 to verify.",
    "HTML": "<p>Use code <b>481920</b></p>",
    "Attachments": [{"FileName": "x.pdf", "ContentType": "application/pdf", "Size": 12}],
}


def test_summary_normalizes_pascalcase():
    s = _to_summary(MAILPIT_MSG)
    assert s.id == "abc123"
    assert s.from_.address == "no-reply@acme.test"
    assert s.to[0].address == "signup-7@inbox.example"
    assert s.subject == "Your code is 481920"
    assert s.attachments[0].filename == "x.pdf"


def test_message_includes_bodies():
    m = _to_message(MAILPIT_MSG)
    assert "481920" in m.text
    assert "<b>481920</b>" in m.html


def test_parse_dt_handles_z_suffix():
    dt = _parse_dt("2026-06-04T10:00:00Z")
    assert dt == datetime(2026, 6, 4, 10, 0, tzinfo=timezone.utc)


def test_parse_dt_bad_input_is_epoch():
    assert _parse_dt("not-a-date").year == 1970


def test_send_request_from_alias():
    req = SendRequest(**{"to": "a@b.c", "subject": "hi", "from": "me@x.y"})
    assert req.from_ == "me@x.y"


def test_console_sender_reports_sent():
    res = ConsoleSender().send(SendRequest(to="a@b.c", subject="hi", text="yo"))
    assert res.sent is True
    assert res.status == "SENT"
    assert res.provider == "CONSOLE"
    assert res.message_id
