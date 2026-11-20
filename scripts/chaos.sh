#!/bin/sh
# Break Orion on purpose: send a burst of summarize requests, kill the worker mid-flight,
# restart it, and report how many summaries exist against how many were requested.
set -eu
API="${ORION_API_URL:-http://localhost:8000}"
N=20

ID=$(curl -s -X POST "$API/transcripts" -H 'content-type: application/json' \
  -d '{"title":"chaos","speaker":"chaos","body":"One. Two. Three. Four."}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["id"])')

i=0
while [ "$i" -lt "$N" ]; do
  curl -s -o /dev/null -X POST "$API/transcripts/$ID/summarize"
  i=$((i + 1))
done
docker compose kill worker >/dev/null
sleep 2
docker compose start worker >/dev/null
sleep 10
COUNT=$(curl -s "$API/transcripts/$ID" | python3 -c 'import sys,json; print(len(json.load(sys.stdin)["summaries"]))')
echo "requested $N summaries, stored $COUNT (expected: one)"
