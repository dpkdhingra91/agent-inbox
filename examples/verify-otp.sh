#!/usr/bin/env bash
# Wait for a verification email and pull the OTP out of it.
#
# Usage: ./verify-otp.sh signup-7@inbox.example
# Env:   AGENT_INBOX_URL (default http://127.0.0.1:8080)
#        AGENT_INBOX_API_KEY (optional)
set -euo pipefail

ADDR="${1:?usage: verify-otp.sh <recipient-address>}"
BASE="${AGENT_INBOX_URL:-http://127.0.0.1:8080}"
AUTH=()
[ -n "${AGENT_INBOX_API_KEY:-}" ] && AUTH=(-H "Authorization: Bearer ${AGENT_INBOX_API_KEY}")

echo "Waiting for mail to ${ADDR} ..." >&2
MSG="$(curl -fsS ${AUTH[@]+"${AUTH[@]}"} -X POST "${BASE}/v1/wait" \
  -H 'Content-Type: application/json' \
  -d "{\"to\":\"${ADDR}\",\"timeout_s\":60}")"

# Grab the first 4-8 digit run from subject + body.
CODE="$(printf '%s' "$MSG" | python3 -c '
import sys, json, re
m = json.load(sys.stdin)
text = " ".join([m.get("subject", ""), m.get("text", ""), m.get("html", "")])
match = re.search(r"\b(\d{4,8})\b", text)
print(match.group(1) if match else "")
')"

if [ -z "$CODE" ]; then
  echo "No numeric code found in the message." >&2
  exit 1
fi
echo "$CODE"
