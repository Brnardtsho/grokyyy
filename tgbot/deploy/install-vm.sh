#!/usr/bin/env bash
# Installer for a small always-on Ubuntu VM (GCP e2-micro, Oracle micro/A1, any Ubuntu/Debian box). Run with sudo.
# Secrets are passed as environment variables in YOUR shell (never in a chat) and are written to a 0600 file:
#   sudo TELEGRAM_BOT_TOKEN='...' ADMIN_IDS='123456' bash install-vm.sh
# It does NOT auto-update; update manually after reviewing the diff.
set -euo pipefail
REPO_URL="${REPO_URL:-https://github.com/Brnardtsho/grokyyy}"
REF="${REF:-claude/okx-automated-trading-44ok84}"
DIR=/opt/okxbot
export DEBIAN_FRONTEND=noninteractive
command -v git >/dev/null && command -v curl >/dev/null || { apt-get update -qq && apt-get install -y -qq git curl ca-certificates; }
# 1 GB machines need swap for the Docker build.
MEM_MB=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo)
if [ "$MEM_MB" -lt 1500 ] && [ -z "$(swapon --show --noheadings)" ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
mkdir -p /var/lib/okxbot && chmod 700 /var/lib/okxbot && chown 10001:10001 /var/lib/okxbot
if [ ! -d "$DIR/.git" ]; then git clone --depth 1 --branch "$REF" "$REPO_URL" "$DIR"; else git -C "$DIR" fetch --depth 1 origin "$REF" && git -C "$DIR" checkout -q FETCH_HEAD; fi
cd "$DIR/tgbot/deploy"
if [ ! -f bot.env ]; then
  if [ -n "${TELEGRAM_BOT_TOKEN:-}" ]; then
    umask 077
    printf 'TELEGRAM_BOT_TOKEN=%s\nADMIN_IDS=%s\nLIVE_ENABLED=false\nMAX_AMOUNT=1000\n' "$TELEGRAM_BOT_TOKEN" "${ADMIN_IDS:-}" > bot.env
  else
    cp bot.env.example bot.env; chmod 600 bot.env
    echo "Edit $DIR/tgbot/deploy/bot.env (sudo nano), or rerun with TELEGRAM_BOT_TOKEN set."; exit 0
  fi
fi
docker compose up -d --build
docker compose ps
echo "---- last log lines:"; sleep 6; docker compose logs --tail 15 bot
