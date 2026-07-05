# Agent Inbox

A real mailbox for coding agents. Give your Claude Code / Codex / any-harness agent
an email address it can **receive** to and **send** from, over one small REST API.

Two things it unlocks:

1. **Close email verification loops without a human.** Sign up for something, then
   `POST /v1/wait` blocks until the OTP / magic-link / confirmation lands, and your
   agent reads the code straight out of the message.
2. **Let agents talk — to each other and to the world.** `POST /v1/send` puts real
   mail out through a pluggable provider (SMTP relay, Resend, …).

It's a thin, stable API in front of [Mailpit](https://github.com/axllent/mailpit)
(the proven receive + store engine) plus a small pluggable sender. Self-hosted, MIT,
no third-party SaaS required.

## Quickstart (local, no domain needed)

```bash
git clone <your-repo-url> agent-inbox && cd agent-inbox
docker compose up -d --build
./scripts/smoke.sh        # sends a message, waits for it, asserts the round-trip
```

That's it. The gateway is on `http://127.0.0.1:8080`, Mailpit's debug UI on
`http://127.0.0.1:8025`. In local mode the sender is wired straight to Mailpit, so
send → wait → read works offline — perfect for CI and for testing your own app's
email flows. (Local mode can't catch mail from *external* providers; for that, see
[Self-hosting](docs/SELF_HOST.md).)

### Catch a verification code

```bash
# point your app's signup at  anything@inbox.local  (any prefix works — catch-all),
# trigger the send, then:
./examples/verify-otp.sh anything@inbox.local
# -> prints the 4-8 digit code from the email
```

### Send a message

```bash
./examples/send.sh someone@example.com "Hello from my agent" "This is the body."
```

## How it fits together

```
            ┌──────────────────────────── your host ────────────────────────────┐
 incoming   │                                                                    │
 mail  ─────┼──▶ Mailpit (SMTP :25 / store)            gateway (FastAPI :8080)    │
 (public)   │        ▲                                   │  GET  /v1/messages     │
            │        └────────── read (internal) ────────┤  GET  /v1/messages/:id │
 your agent ┼───────────────── REST (Bearer key) ───────▶│  POST /v1/wait         │
            │                                             │  POST /v1/send ──┐     │
            │                                             └──────────────────┼─────┤
            │                       pluggable sender (smtp | resend | …) ◀───┘     │
            └────────────────────────────────────────────────────────────────────┘
```

Mailpit is never exposed publicly — only the gateway is. The gateway holds the API
key; Mailpit stays on the internal Docker network.

## Docs

- [API reference](docs/API.md) — the REST contract (the agent surface)
- [Wiring an agent](docs/AGENTS.md) — point Claude Code / Codex at it
- [Self-hosting for real mail](docs/SELF_HOST.md) — domain + MX + port 25 + TLS

## Repo layout

```
gateway/        FastAPI service: the REST surface + senders + Mailpit client
docker-compose.yml          local profile (default)
docker-compose.public.yml   overlay for real inbound mail
docs/           API, agent wiring, self-host guide
examples/       verify-otp.sh, send.sh
scripts/        smoke.sh (live round-trip test)
```

## License

MIT — see [LICENSE](LICENSE).

---

*Extracted from the production stack behind [AI Interview Agents](https://www.aiinterviewagents.com) — an AI voice interview platform.*
