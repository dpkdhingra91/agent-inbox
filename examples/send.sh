#!/usr/bin/env bash
# Send an email through the gateway.
#
# Usage: ./send.sh to@example.com "Subject line" "Body text"
# Env:   AGENT_INBOX_URL (default http://127.0.0.1:8080), AGENT_INBOX_API_KEY (optional)
set -euo pipefail

TO="${1:?usage: send.sh <to> <subject> <body>}"
SUBJECT="${2:?missing subject}"
BODY="${3:?missing body}"
BASE="${AGENT_INBOX_URL:-http://127.0.0.1:8080}"
AUTH=()
[ -n "${AGENT_INBOX_API_KEY:-}" ] && AUTH=(-H "Authorization: Bearer ${AGENT_INBOX_API_KEY}")

curl -fsS ${AUTH[@]+"${AUTH[@]}"} -X POST "${BASE}/v1/send" \
  -H 'Content-Type: application/json' \
  -d "$(python3 -c 'import json,sys; print(json.dumps({"to":sys.argv[1],"subject":sys.argv[2],"text":sys.argv[3]}))' "$TO" "$SUBJECT" "$BODY")"
echo
