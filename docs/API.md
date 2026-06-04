# API reference

Base URL (local): `http://127.0.0.1:8080`. All routes are versioned under `/v1`.

## Auth

If `AGENT_INBOX_API_KEY` is set, every route except `/v1/health` requires:

```
Authorization: Bearer <AGENT_INBOX_API_KEY>
```

If the key is unset, the API is open — fine for localhost, **not** for public
deployments. Set a key whenever the gateway is reachable from the network.

## Message shape

```jsonc
{
  "id": "abc123",
  "from": { "name": "Acme", "address": "no-reply@acme.test" },
  "to":   [ { "name": "", "address": "signup-7@inbox.example" } ],
  "subject": "Your code is 481920",
  "date": "2026-06-04T10:00:00Z",
  "snippet": "Use code 481920 to verify.",
  "attachments": [ { "filename": "x.pdf", "content_type": "application/pdf", "size": 12 } ],
  // text + html present only on GET /v1/messages/:id and POST /v1/wait
  "text": "Use code 481920 to verify.",
  "html": "<p>Use code <b>481920</b></p>"
}
```

## Endpoints

### `GET /v1/health`
No auth. `{ "status": "ok", "sender": "smtp", "auth": true }`.

### `GET /v1/messages`
List recent messages (summaries — no body). Optional filters become a Mailpit search:

| query param | meaning |
|---|---|
| `to`      | recipient address contains |
| `from`    | sender address contains |
| `subject` | subject contains |
| `limit`   | 1–200, default 25 |

```bash
curl -s "$BASE/v1/messages?to=signup-7@inbox.example&limit=5" -H "Authorization: Bearer $KEY"
```

### `GET /v1/messages/{id}`
Full message including `text` + `html`. `404` if not found.

### `POST /v1/wait`
**The verification-loop primitive.** Blocks until a message matching the filters
arrives, or until `timeout_s`. Only matches mail received *after* the call started,
so a stale message never satisfies a fresh loop. `408` on timeout.

```jsonc
// request
{ "to": "signup-7@inbox.example", "subject_contains": "code", "timeout_s": 60 }
```

```bash
curl -s -X POST "$BASE/v1/wait" -H "Authorization: Bearer $KEY" \
  -H 'Content-Type: application/json' \
  -d '{"to":"signup-7@inbox.example","timeout_s":60}'
# -> a full message object (with text + html). Extract your code from it.
```

`timeout_s` is clamped to `AGENT_INBOX_WAIT_MAX_TIMEOUT` (default 300s). The server
polls Mailpit every `AGENT_INBOX_WAIT_POLL_INTERVAL` (default 1s).

### `POST /v1/send`
Send mail through the configured provider. Returns a uniform result.

```jsonc
// request
{ "to": "someone@example.com", "subject": "Hi", "text": "plain body",
  "html": "<p>rich body</p>", "from": "agent@yourdomain.com", "reply_to": "agent@yourdomain.com" }
```

```jsonc
// response
{ "sent": true, "status": "SENT", "message_id": "<...>", "provider": "SMTP", "error": "" }
```

`from`, `html`, and `reply_to` are optional (`from` defaults to
`AGENT_INBOX_DEFAULT_FROM`). On failure: `{ "sent": false, "status": "FAILED",
"provider": "...", "error": "<reason>" }`.

### `DELETE /v1/messages`
Clear the whole inbox (handy between CI test cases). `DELETE /v1/messages/{id}`
deletes one.

## Interactive docs

FastAPI serves OpenAPI/Swagger at `GET /docs` and the schema at `GET /openapi.json`.
