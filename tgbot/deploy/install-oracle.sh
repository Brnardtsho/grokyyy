#!/usr/bin/env bash
# Idempotent installer for an Oracle Always Free VM (Ubuntu, arm64 or x86_64). Run as root (sudo).
# It does NOT auto-update: updates are manual (see README) so a compromised branch cannot silently run on
# a machine that holds users' trading tokens.
set -euo pipefail
REPO_URL="${REPO_URL:-https://github.com/Brnardtsho/grokyyy}"
REF="${REF:-claude/okx-automated-trading-44ok84}"     # pin to a reviewed tag/commit once released
DIR=/opt/okxbot
if ! command -v docker >/dev/null; then curl -fsSL https://get.docker.com | sh; fi
mkdir -p /var/lib/okxbot && chmod 700 /var/lib/okxbot
chown 10001:10001 /var/lib/okxbot
if [ ! -d "$DIR/.git" ]; then git clone --depth 1 --branch "$REF" "$REPO_URL" "$DIR"; else git -C "$DIR" fetch --depth 1 origin "$REF" && git -C "$DIR" checkout -q FETCH_HEAD; fi
cd "$DIR/tgbot/deploy"
if [ ! -f bot.env ]; then cp bot.env.example bot.env; chmod 600 bot.env; echo "Fill in $DIR/tgbot/deploy/bot.env (sudo nano), then run this script again."; exit 0; fi
docker compose up -d --build
docker compose ps
