#!/usr/bin/env bash
# End-to-end smoke test against a running gateway (local profile).
# Sends a message with a known code, waits for it, asserts it round-trips.
#
# Usage: ./scripts/smoke.sh   (expects `docker compose up` already running)
set -euo pipefail

BASE="${AGENT_INBOX_URL:-http://127.0.0.1:8080}"
AUTH=()
[ -n "${AGENT_INBOX_API_KEY:-}" ] && AUTH=(-H "Authorization: Bearer ${AGENT_INBOX_API_KEY}")
# ${AUTH[@]+...} so an empty array is safe under `set -u` on bash 3.2 (macOS).

ADDR="smoke-$$@inbox.local"
CODE="$(( (RANDOM % 900000) + 100000 ))"

echo "1/3 health"
curl -fsS ${AUTH[@]+"${AUTH[@]}"} "${BASE}/v1/health" >/dev/null

echo "2/3 send -> ${ADDR} (code ${CODE})"
curl -fsS ${AUTH[@]+"${AUTH[@]}"} -X POST "${BASE}/v1/send" \
  -H 'Content-Type: application/json' \
  -d "{\"to\":\"${ADDR}\",\"subject\":\"Your code is ${CODE}\",\"text\":\"Verify with ${CODE}\"}" >/dev/null

echo "3/3 wait + assert"
GOT="$(curl -fsS ${AUTH[@]+"${AUTH[@]}"} -X POST "${BASE}/v1/wait" \
  -H 'Content-Type: application/json' \
  -d "{\"to\":\"${ADDR}\",\"timeout_s\":30}" \
  | python3 -c 'import sys,json,re;m=json.load(sys.stdin);x=re.search(r"\d{6}",m.get("subject",""));print(x.group(0) if x else "")')"

if [ "$GOT" = "$CODE" ]; then
  echo "PASS: round-trip code matched (${GOT})"
else
  echo "FAIL: expected ${CODE}, got '${GOT}'"; exit 1
fi
