# OKX Trade Log

Context file so a new session can resume work. Contains NO credentials, balances or account IDs. Never add any.

## Setup
- Tool: `okx` CLI (`@okx_ai/okx-trade-cli`), OAuth login, site: global, live mode.
- If `okx auth status --json` is not `logged_in`: run `okx auth login --manual --site global` and give the user the URL + code. The `okx-auth` binary may need a manual `curl` download from `static.coinall.ltd/upgradeapp/tools/oauth/linux-x64/` (verify sha256 from `checksum.json`) because the CLI's own downloader ignores the proxy. The environment must allow `www.okx.com` and `static.coinall.ltd`.

## Rules (set with the user, who delegated full discretion and allowed cautious leverage)
- Spot allowed on any liquid USDT pair (24h volume > 20M USDT; no illiquid or thin small caps, no stablecoin pairs). Perp swaps (USDT-margined) allowed with leverage, under the limits below. No options, no bots.
- Leverage max 3x, ISOLATED margin only, never cross. Perps only on BTC/ETH/SOL/XRP/DOGE/HYPE.
- Only one leveraged position at a time.
- Risk per trade (distance entry to stop x size) <= 3% of equity (user asked on 2026-11-17 to double the numbers; was 1.5%); at most 40% of equity as margin (was 25%).
- Every entry has a stop-loss on OKX at entry time (attached TP/SL or OCO). No entry without a stop. Never move a stop further away.
- Liquidation price must be at least 2x farther from entry than the stop.
- Never withdraw or transfer out.
- Stop trading and tell the user if equity falls ~15% below the starting equity (start: ~76 USDT). After 3 consecutive losses, pause new entries for 24h.
- Message the user only on: trade closed (P&L), new trade opened, stop-rule hit, or new login needed. No routine reports.

## Active strategy (changed 2026-11-21): C = daily Donchian trend following, BTC + ETH + SOL perps only
- Why: the 1H pullback short lost 3 trades in a row and has no validated edge; 4H breakout+retest (V1) and 4H EMA50 pullback (V2) FAILED 3-year backtests (PF < 1.3). C passed all 6 windows (PF 1.70-11.58) but with only 4-7 trades per window, so evidence is weak. Funding arbitrage: DO NOT ENTER (2-6% gross annualized, below Earn).
- Rules (fixed, see tools/strategy_c_donchian_1d.py): evaluate on each CLOSED daily candle. LONG if close > highest high of previous 55 days; SHORT if close < lowest low of previous 55 days. Exit when close crosses the opposite 20-day channel. Initial stop 2 x ATR(20) placed on OKX at entry (OCO, never widened). One position at a time, 3x isolated max.
- Risk per trade 2% of equity (tested at 1%; 2% is within the 3% cap). Daily profit is NOT a goal or promise: expect about 5-7 trades per year per coin; most days there is no trade.
- SOL added 2026-11-21: strategy C on SOL passed by the rule (PF 18.64 / 0.95 / 4.58) but window 1 rests on 3 trades, so weak evidence.
- Strategy D (1H Donchian + trend filter, ~0.4 trades/day) FAILED on BTC, ETH and SOL (PF 0.87-1.60, DD up to -29%): not traded. Intraday churning loses to fees without an edge.
- Do not open any other discretionary trade type. The 24h pause after 3 losses applies until 2026-11-22 13:30 UTC.

## Supervision
- Scheduled task `OKX trade supervision` (every 4 hours) wakes the session. Helper scripts: `tools/watch.py` (read-only event watcher, run via Monitor) and `tools/scan.py` (read-only scanner + sizing under the rules).

## Trades
| # | Opened (UTC) | Pair | Entry | TP | SL | Status | Result |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-16 17:02 | BTC-USDT | 64,951 | 67,500 | 63,000 | CLOSED at SL 63,000 (2026-11-18 ~16:04) | about -0.6 USDT net of fees |
| 2 | 2026-11-17 11:49 | SOL-USDT-SWAP short 3x isolated, 1.2 SOL | 73.37 | 71.56 | 73.25 (moved from 74.59 after +2%) | CLOSED at TP 71.57 (2026-11-17 15:48 UTC) | +2.07 USDT net of fees (~+2.7% of equity) |
| 3 | 2026-11-17 17:50 | XRP-USDT-SWAP short 3x isolated, 95 XRP (0.95 contracts) | 0.9589 | 0.934 | 0.9757 | CLOSED at SL 0.9757 (2026-11-17 21:20 UTC) | -1.69 USDT net of fees (~-2.2% of equity) |

| 4 | 2026-11-21 12:15 | BTC-USDT-SWAP short 3x isolated, 0.15 contracts | 58,191 | 56,186 | 59,558 | CLOSED at SL ~59,547 (2026-11-21 13:23) | about -2.1 USDT net of fees |

Rationale #4: 1H pullback short per strategy notes (px<EMA20<EMA50, RSI1H 43.6), stop 1.5 x ATR1H, TP 1.5R, risk under 3% of equity, margin under 40%.

Rationale #1: BTC in a sharp downtrend (80.5k to 65k in two weeks, below EMA20) but 4H RSI ~34 (oversold). Small probe for a short bounce, risk about 0.8% of equity.

## Strategy notes
- 2026-11-17 backtest (tools/backtest.py, 300 candles of 1H/15m, 5 coins, 0.1% round-trip fee, ONE downtrend regime of ~12 days, so regime-biased, not proof of edge): RSI<30 long and breakouts lost; short on pullback in downtrend (px < EMA20 < EMA50, RSI 40-55 on 1H, stop 1.5 ATR, target 1.5R) was best on 1H (64 trades, 61% win, +0.38% avg); 15m results weak.
- Entry rule adopted for small-size trials: pullback short in downtrend per above, perp, max 3x, isolated, risk 1.5% equity. Do not open it on a coin where an opposite spot position is open (they cancel). Re-test when the regime changes.

- 2026-11-17 grid-bot simulation (spot grid, 40 USDT, 20 grids, same 12-day downtrend): total PnL -6 to -9 USDT (-15% to -23%), realized only +0.1 to +0.25 USDT. A grid is NOT better than waiting in a falling market; it only works in a sideways range. Re-test if the market turns sideways (low ATR, flat EMA20/50).

Rationale #2: 1H pullback short per strategy notes (px<EMA20<EMA50, RSI1H 51), stop 1.5 x ATR1H, TP 1.5R, risk ~2% of equity, margin ~40% cap.

- Tally 2026-11-17 21:20 UTC: SOL short +2.07, XRP short -1.69 (stopped out), BTC long still open. Consecutive losses: 1.

- Tally 2026-11-21: BTC long stopped out (about -0.6 USDT). Consecutive losses: 2 (XRP, BTC); a third loss triggers the 24h pause. Supervision is hourly; ignore backlogs of identical queued triggers after container restarts.

- 2026-11-21 13:23: trade 4 stopped out (about -2.1 USDT). Consecutive losses: 3 (XRP, BTC, BTC) -> 24h pause on new entries until about 2026-11-22 13:30. Rule check: 1H pullback short lost 3 in a row in a falling market that bounced; review before resuming.

- 2026-11-21: USER-AUTHORIZED ACTIVE EXPERIMENT: strategy D (tools/strategy_d_1h.py) on BTC/ETH/SOL perps with a HARD loss budget of 1 USDT total (fees included). Risk per trade 0.25 USDT, 3x isolated max, OCO stop 1.5 ATR + TP 1.5R on OKX, one position, close after 24h. Stop trading D when cumulative realized loss reaches 1 USDT. If cumulative profit shows, user allows scaling up (double risk per trade). Strategy D failed its backtest, so expectation is negative; this is a bounded test.
- 2026-11-22 04:45 UTC: ACTIVE EXPERIMENT trade 1: SOL-USDT-SWAP short 3x isolated, 0.55 SOL, entry 69.72, TP 69.04, SL 70.19 (OCO live), risk about 0.25 USDT. No clean setup existed (15m RSI about 30 on all coins, no D signal); taken as a user-requested bounded coin-flip, not an edge. Loss budget used so far: 0 realized.
- 2026-11-22 05:16 UTC: experiment trade 1 (SOL short) CLOSED at take-profit 69.04: about +0.34 USDT net of fees. Experiment realized P&L so far: +0.34 (loss budget untouched). One win is not evidence of an edge.

## Later tasks (user asked 2026-11-22, NOT started)
- Independent continuation when the agent stops: user-requested "AI model supervises with full freedom and continues after Claude stops". Needs (all provided by the USER, never pasted in chat): a Trade-only OKX API key (no withdraw), the Studio token for lfm25 (jonsnow-org/Ttbik, endpoint style /v1/chat/completions), a host (GitHub Actions or ModelScope Studio). Keep exchange-side stops and a total loss cap in code, outside the model's discretion (Ttbik docs: LFM2.5 invented a tool result once). Build in dry-run first.
- Evaluate free open-source options (Freqtrade/FreqAI, Hummingbot, Kronos forecasting model, TradingAgents) with the same fixed backtest standard before delegating anything.

## Forward paper test (no real money) - started 2026-11-29
- User asked to stop active trading (2026-11-29). All real-money trading and the 4h supervisor are OFF.
- Paper-only hypothesis: fade false session-range breakouts on XAU, XAG, TSLA, NVDA, AAPL perps (tools/paper_orb_fade.py, rules fixed in its docstring).
- Counting starts 2026-11-30 UTC. Results are appended by re-running the script (tools/paper_results/orb_fade.csv, unit R, no balances).
- Pass rule fixed in advance: >= 60 pooled trades and >= 20 days, profit factor >= 1.3, max drawdown <= 10R -> candidate only (weak evidence). Otherwise drop.
- Earlier tests that FAILED (3y crypto data / available metals+stock data): 4H breakout-retest, 4H EMA50 pullback, 1H Donchian+EMA, 1H RSI reversion, 15m EMA21 pullback, Bollinger reversion with ADX regime, 20-bar breakout with ADX, weekly and daily cross-sectional momentum, 1H pullback and Bollinger dip-buy on XAU/XAG, session-range breakout (long the breakout) on XAU/XAG/TSLA/NVDA/AAPL.

## High-risk mode (user-approved 2026-11-29): dedicated cap 10 USDT, 5x isolated, SL+TP on OKX for every trade, daily loss cap 3 USDT
- Trade H1: SOL-USDT-SWAP SHORT 0.71 contracts at 70.37, SL 71.57, TP 67.98 (OCO live on OKX). Result: closed at stop (SL 71.57 hit), loss about -0.90 USDT incl. fees.
- Grid G1 (user asked: buy dips / sell rises on a monitored basis, 2026-12-05): OKX native spot grid BTC-USDT, range 39990.5-45095.7, 12 cells, 10 USDT invested, stop-loss trigger 36000 (server-side, runs without me). BTC had just fallen ~29% in 3 days (volatile regime). Backtest: median +2%/30d but mean about -0.3% and worst window -26%; expectation is about flat, not a profit engine.
- Grid G2 (user instruction 2026-12-05: use the remaining funds on gold): OKX native spot grid XAUT-USDT, range 3637.3-3862.3, 8 cells, 60 USDT invested, server-side stop-loss 3528.2. Backtest on XAU 1H (20 months): median +1.0%/30d, mean about -0.1 to -0.3%, worst month -5% (with stop), recent third weaker. User declined SOL/XRP grids.

## 2026-12-19 quick-trade experiment (user-requested): PEPE-USDT-SWAP long, 3x isolated, market entry ~4.156e-06, exchange-side OCO SL 4.0936e-06 / TP 4.2599e-06, max planned loss ~1 USDT (1.5% of equity). Unvalidated idea (1H momentum after +9% day); outcome: closed by the exchange stop at ~4.1e-06 (17:25 UTC), loss about -0.96 USDT incl. fees (within the planned ~1 USDT). Experiment result: loss; no further quick trades without approval.

## 2026-12-20 live-path verification (bot code, owner account): PEPE-USDT-SWAP smallest contract (0.1) long with stop+TP attached, read back, closed. Order 0.9s, close 0.9s. Cost about 0.01 USDT. Account flat afterwards.
