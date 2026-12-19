#!/bin/sh
# Setup for a bare Ample python-3.12 server (x86_64, ~550 MB free disk). Idempotent.
# Installs Node (for the OKX CLI), the OKX CLI + okx-auth, the bot code and its Python deps. No secrets here.
set -eu
REF="${REF:-claude/okx-automated-trading-44ok84}"
NODE_VER="${NODE_VER:-v22.12.0}"
mkdir -p /opt/okx /srv/okxbot /var/lib/okxbot
if [ ! -x /opt/node/bin/node ]; then rm -rf /opt/node
  curl -fsSL "https://nodejs.org/dist/${NODE_VER}/node-${NODE_VER}-linux-x64.tar.gz" -o /tmp/node.tgz
  mkdir -p /opt/node && tar -xzf /tmp/node.tgz -C /opt/node --strip-components=1 && rm -f /tmp/node.tgz
fi
export PATH=/opt/node/bin:$PATH
if [ ! -x /opt/okx/.okx/bin/okx-auth ]; then
  HOME=/opt/okx npm install -g @okx_ai/okx-trade-cli
fi
if [ ! -d /srv/okxbot/src/.git ]; then git clone --depth 1 --branch "$REF" https://github.com/Brnardtsho/grokyyy /srv/okxbot/src
else git -C /srv/okxbot/src fetch --depth 1 origin "$REF" && git -C /srv/okxbot/src checkout -q FETCH_HEAD; fi
python3 -m venv /srv/okxbot/venv
/srv/okxbot/venv/bin/pip install -q -r /srv/okxbot/src/tgbot/requirements.txt
chmod 700 /var/lib/okxbot
cd /srv/okxbot/src/tgbot && OKX_AUTH_BIN=/opt/okx/.okx/bin/okx-auth DATA_DIR=/tmp/t /srv/okxbot/venv/bin/python -m unittest tests/test_all.py 2>&1 | tail -3
echo "setup ok"
