# Wiring an agent to Agent Inbox

The surface is plain HTTP/JSON, so any agent that can run `curl` (or do an HTTP
request) can use it. No SDK, no MCP server required — though you can wrap it in
either if you want.

## The two calls that matter

- **Receive / verify:** `POST /v1/wait` — block until the email arrives, read the code.
- **Send:** `POST /v1/send`.

## Claude Code / Codex

Both run shell commands, so the simplest integration is: tell the agent the base
URL + key and let it `curl`. Put this in your project's `CLAUDE.md` (or `AGENTS.md`
for Codex):

```markdown
## Email (Agent Inbox)

You have a mailbox at `https://mail.example.com` (key in env `AGENT_INBOX_API_KEY`).
- Use any `<anything>@inbox.example.com` address when a flow needs an email.
- To read a verification code, block on it:
  curl -fsS -X POST "$AGENT_INBOX_URL/v1/wait" \
    -H "Authorization: Bearer $AGENT_INBOX_API_KEY" -H 'Content-Type: application/json' \
    -d '{"to":"<the-address-you-used>","subject_contains":"code","timeout_s":60}'
- To send mail: POST /v1/send with {to, subject, text, html?}.
```

That's enough for the agent to drive signups end-to-end: pick an address, trigger
the send, wait, extract the code, continue.

### A verification loop, end to end

```bash
ADDR="signup-$(date +%s)@inbox.example.com"
# 1. use $ADDR in the signup form your agent is driving ...
# 2. block until the code email lands:
MSG=$(curl -fsS -X POST "$AGENT_INBOX_URL/v1/wait" \
  -H "Authorization: Bearer $AGENT_INBOX_API_KEY" -H 'Content-Type: application/json' \
  -d "{\"to\":\"$ADDR\",\"timeout_s\":90}")
# 3. pull the code:
echo "$MSG" | python3 -c 'import sys,json,re;print(re.search(r"\d{4,8}"," ".join(json.load(sys.stdin).get(k,"") for k in ("subject","text","html"))).group())'
```

`examples/verify-otp.sh` packages exactly this.

## Wrapping it (optional)

Because the surface is small and stable, wrapping it is cheap:

- **MCP server:** expose three tools — `wait_for_email(to, subject_contains, timeout_s)`,
  `read_email(id)`, `send_email(to, subject, body)` — each a one-line proxy to the
  REST endpoints above. Works in both Claude Code and Codex.
- **Skill / slash command:** a Claude Code skill that runs `examples/verify-otp.sh`.

The REST contract is the source of truth; any wrapper just forwards to it.

## Agent-to-agent mail

Give each agent its own address (`planner@inbox.example.com`,
`worker@inbox.example.com`). One sends with `POST /v1/send`; the other blocks on
`POST /v1/wait` filtered by `from`. The inbox is shared, addresses keep lanes apart.
