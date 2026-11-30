#!/usr/bin/env bash
# Called only AFTER durable Telegram receipt persistence, inside the existing
# shared main-job-data-publish lock. Never resend an uncertain/inflight claim.
set -euo pipefail
git fetch origin main
git reset --hard origin/main
python3 - <<'PY'
import json, os
from pathlib import Path
cfg = json.loads(Path("data/whapi-channel-config.json").read_text())
assert cfg.get("version") == 1
assert cfg.get("channelName") == "HD Career Updates"
assert cfg.get("channelId") == "120363419928883930@newsletter"
assert cfg.get("maxPostsPerDay") == 10
if not cfg.get("enabled"):
    raise SystemExit("Whapi owner opt-in disabled")
if os.getenv("WAHA_CHANNEL_ENABLED", "").lower() == "true":
    raise SystemExit("Refuse simultaneous Whapi and WAHA")
if os.getenv("WHAPI_CHANNEL_ID") != cfg["channelId"] or len(os.getenv("WHAPI_TOKEN", "")) < 16:
    raise SystemExit("Whapi destination or credential configuration invalid")
PY
export WHAPI_CHANNEL_ENABLED=true
git config user.name "HD Careers Paired Delivery"
git config user.email "actions@users.noreply.github.com"
persist() {
  git add data/whatsapp-channel-deliveries.json
  if git diff --cached --quiet; then return 0; fi
  git commit -m "$1"
  for attempt in 1 2 3 4 5; do
    if git push origin HEAD:main; then return 0; fi
    git fetch origin main
    if ! git rebase origin/main; then
      git rebase --abort || true
      echo "::error::Whapi ledger conflict; preserve artifact, do not send or retry uncertain claim."
      return 1
    fi
    sleep 2
  done
  echo "::error::Could not persist Whapi ledger safely."
  return 1
}
claim_output=$(mktemp)
trap 'rm -f "$claim_output"' EXIT
GITHUB_OUTPUT="$claim_output" python3 scripts/whapi_channel_relay.py claim
# A failed claim push MUST abort before the provider call.
persist "Persist paired Whapi pre-send claim"
if ! grep -qx 'claimed=true' "$claim_output"; then
  echo "No eligible confirmed Telegram receipt for direct WhatsApp delivery; fallback remains armed."
  exit 0
fi
result=0
python3 scripts/whapi_channel_relay.py send || result=$?
# Save accepted/skipped/uncertain outcomes before returning.
persist "Record paired Whapi delivery outcome"
if (( result != 0 )); then
  echo "::error::Whapi outcome requires reconciliation; do not blindly repost."
  exit "$result"
fi
