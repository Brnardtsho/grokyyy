# OKX trading Telegram bot (Phase 1)

A Telegram bot that links a user's OKX account with an **OAuth link + code** (no password, no API key),
lets them pick an allocation (10 / 20 / 50 / 75 / 100 USDT, or a custom amount), and is the place where
automated strategies will run. **Phase 1 contains no trading engine.** It is onboarding, consent, safety
commands and read-only status. Real trading is gated off by default.

> Risk: this is an experimental robot. Nothing here guarantees profit and users can lose money.
> None of the strategies researched in this repository has shown a stable, validated edge yet.

## What works now
| Command | What it does |
|---|---|
| `/start` | shows the disclaimer; the user must accept before anything else works |
| `/connect` | starts the OKX OAuth device flow: bot replies with a link and a code, then confirms when approved |
| `/amount` | buttons 10/20/50/75/100 or "other" (typed amount, validated against min/max and the real balance) |
| `/mode` | paper (default) or live; live needs `LIVE_ENABLED=true`, the user in the allowlist, a connected account, an amount and typing `LIVE` |
| `/status` | link, mode, amount, trading state, and (read-only) balance and open positions |
| `/pause` `/resume` | stop / allow new positions |
| `/panic` | pause, switch to paper and close every open position (cancels attached TP/SL) |
| `/logout` | revokes the bot's access and deletes that user's data directory |
| `/disclaimer` `/lang` | disclaimer text, Arabic / English |

## How login works (verified)
`okx-auth login --site global --manual` registers an OAuth client and prints `{userCode, verificationUri, expiresIn}`;
the user opens the link on okx.com and types the code; `okx-auth status` flips from `pending` to `logged_in`.
Every Telegram user gets their own `HOME` (`DATA_DIR/users/<id>`), so each user has a separate OAuth client and
tokens; the bot never sees a password. The `okx` CLI is then run with that user's `HOME`.

## Security rules enforced in code
- Command allowlist (`okx_client.run_okx`): only balance/positions/ticker/candles and swap place/close/cancel/orders.
  There is no code path for withdrawals or transfers (tested).
- Live trading is off unless the operator sets `LIVE_ENABLED=true` **and** the user is in `LIVE_ALLOWLIST`.
- `risk.py`: max loss per trade 1.5% of the allocation, daily loss cap 5%, kill switch at 15% drawdown, leverage <= 3x,
  an exchange-side stop loss is mandatory for every order, instrument allowlist, max 3 open positions.
- Secrets only from environment variables (never committed). The httpx logger is muted because Telegram puts the
  bot token in request URLs.
- Known limits: the OAuth token OKX grants today also carries the `live:asset_transfer` scope and `okx-auth` has no
  option to request fewer scopes. Treat the host as holding sensitive tokens: dedicated machine, `chmod 700` data dir,
  no untrusted code on the same host, no auto-update from a branch.

## Run locally
```bash
pip install -r requirements.txt
export TELEGRAM_BOT_TOKEN=...   # from @BotFather
python bot.py
python -m unittest tests/test_all.py
```
Needs the OKX CLI on the machine: `npm i -g @okx_ai/okx-trade-cli` (downloads `okx-auth` for linux-arm64/x64).

## Deploy (free, does not sleep): Oracle Cloud Always Free
See `deploy/`. `sudo TELEGRAM_BOT_TOKEN=... ADMIN_IDS=... bash deploy/install-vm.sh` installs Docker, creates `/var/lib/okxbot` (700) and the compose
project; fill `deploy/bot.env` (copy of `bot.env.example`), run the script again. Update manually after reviewing the diff.
Do not use Render's free tier for this bot: it sleeps after 15 minutes and its 750 free hours are shared by the account.

## Roadmap
- **Phase 2:** strategy interface + backtest harness (reuse `../tools`), paper engine, risk manager wired to every order,
  server-side OCO on every entry, daily report.
- **Phase 3:** forward paper test for 2-4 weeks. A strategy is only enabled if it passes the fixed rule
  (profit factor >= 1.3 in at least 2 of 3 windows after fees, drawdown <= 25%) **and** the paper test.
- **Phase 4:** live with a tiny cap for the operator only, then decide about wider access (needs legal review: running
  automated trading for other people's accounts may be a regulated activity in some countries).

## Current hosting (2026-12-19): Ample server `okxbot` (1 vCPU / 1 GB, x86_64)
- Set up with `deploy/ample-setup.sh` (Node 22 + OKX CLI + bot + venv under `/srv/okxbot`, data in `/var/lib/okxbot`). Verified there: unit tests pass and the OKX link+code login works.
- The plan gives only 50 "background hours" a month and idle servers freeze after 60 s, so the bot runs in **webhook mode**
  (`WEBHOOK_URL`, `WEBHOOK_SECRET`): Telegram's request wakes it. The login check is a button, not a background poll.
- Still needed to go live: a new bot token from @BotFather delivered **without pasting it in a chat**, then
  `ample service start` (kind web, public) with `TELEGRAM_BOT_TOKEN`, `WEBHOOK_URL`, `WEBHOOK_SECRET`, `ADMIN_IDS`, `LIVE_ENABLED=false`.
- Oracle Always Free is still the better long-term home (no sleep, persistent disk): see `deploy/install-vm.sh`.
