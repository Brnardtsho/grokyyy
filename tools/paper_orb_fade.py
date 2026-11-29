"""FORWARD PAPER TEST - no real money, no orders, public OKX data only.

Hypothesis (declared before the test, NOT tuned): a close outside the session range is a
false breakout more often than not, so FADE it.

Rules (fixed, do not change during the test):
  Assets / session range hours (UTC, 1H candles) / trade window / exit hour
    XAU, XAG        range 00-06, window 07-15, exit 20
    TSLA, NVDA, AAPL range 14,    window 15-19, exit 20   (US session; DST not adjusted)
  For each UTC day on/after START (one trade per asset per day):
    range = high/low of range-hour candles; H = high - low
    first window candle whose close is above the range high -> SHORT at that close
    first window candle whose close is below the range low  -> LONG  at that close
    stop = 1.0*H beyond entry (against the trade), take-profit = 1.0*H in favour
    if neither is hit by the exit-hour candle, exit at that candle's close
    stop wins if both are hit in the same candle
  Costs: fee 0.05%/side + slippage 0.02%/side.
  Result unit: R = P&L / risk (risk = distance to stop), cost included. No balances stored.

Pass rule (declared in advance): after >= 60 pooled trades AND >= 20 days since START,
pooled profit factor >= 1.3 and max drawdown (in R) <= 10 R  -> candidate only.
Otherwise the idea is dropped. Even a pass is weak evidence.
"""
import csv, os, sys, time
import numpy as np
import pandas as pd
import requests

START = "2026-11-30"
FEE, SLIP = 0.0005, 0.0002
CFG = {"XAU-USDT-SWAP": (0, 6, 7, 15, 20), "XAG-USDT-SWAP": (0, 6, 7, 15, 20),
       "TSLA-USDT-SWAP": (14, 14, 15, 19, 20), "NVDA-USDT-SWAP": (14, 14, 15, 19, 20),
       "AAPL-USDT-SWAP": (14, 14, 15, 19, 20)}
OUT = os.path.join(os.path.dirname(__file__), "paper_results", "orb_fade.csv")


def fetch(inst, total=1500):
    url = "https://www.okx.com/api/v5/market/history-candles"
    rows, after = [], None
    while len(rows) < total:
        p = {"instId": inst, "bar": "1H", "limit": "100"}
        if after:
            p["after"] = str(after)
        d = requests.get(url, params=p, timeout=20).json().get("data", [])
        if not d:
            break
        rows.extend(d)
        after = int(d[-1][0]) - 1
        time.sleep(0.12)
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "vol", "vc", "vcq", "cf"])
    for c in ["open", "high", "low", "close"]:
        df[c] = df[c].astype(float)
    df["ts"] = pd.to_datetime(df.ts.astype(np.int64), unit="ms")
    df = df[df.cf == "1"]
    return df.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)


def day_trade(g, r0, r1, t0, t1, x):
    rg = g[(g.h >= r0) & (g.h <= r1)]
    if len(rg) < (r1 - r0 + 1):
        return None
    hi, lo = rg.high.max(), rg.low.min()
    H = hi - lo
    if H <= 0:
        return None
    side = 0
    for _, r in g[(g.h >= t0) & (g.h <= t1)].iterrows():
        if r.close > hi:
            side = -1; break
        if r.close < lo:
            side = 1; break
    if side == 0:
        return None
    ent = r.close
    stop = ent - side * H
    tp = ent + side * H
    xp = None
    later = g[(g.ts > r.ts) & (g.h <= x)]
    if later.empty:
        return None  # day not complete yet
    for _, c in later.iterrows():
        if side == 1:
            if c.low <= stop: xp = stop; break
            if c.high >= tp: xp = tp; break
        else:
            if c.high >= stop: xp = stop; break
            if c.low <= tp: xp = tp; break
    if xp is None:
        if later.h.max() < x:
            return None  # exit hour not reached yet
        xp = later.close.iloc[-1]
    risk = abs(ent - stop)
    gross = (xp - ent) * side
    cost = ent * (FEE * 2 + SLIP * 2)
    return dict(side="LONG" if side == 1 else "SHORT", entry=round(ent, 4), exit=round(xp, 4),
                R=round((gross - cost) / risk, 3))


def main():
    rows = []
    for inst, (r0, r1, t0, t1, x) in CFG.items():
        df = fetch(inst)
        df["d"] = df.ts.dt.strftime("%Y-%m-%d")
        df["h"] = df.ts.dt.hour
        for d, g in df[df.d >= START].groupby("d"):
            t = day_trade(g, r0, r1, t0, t1, x)
            if t:
                rows.append(dict(date=d, asset=inst.split("-")[0], **t))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rows.sort(key=lambda r: (r["date"], r["asset"]))
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "asset", "side", "entry", "exit", "R"])
        w.writeheader()
        w.writerows(rows)
    R = np.array([r["R"] for r in rows])
    days = len({r["date"] for r in rows})
    if len(R) == 0:
        print(f"START={START} trades=0 (no completed paper trades yet)")
        return
    wins, losses = R[R > 0].sum(), abs(R[R <= 0].sum())
    pf = wins / losses if losses > 0 else 999
    eq = np.cumsum(R)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0], eq]))[1:]).min())
    print(f"START={START} trades={len(R)} days_with_trades={days} PF={pf:.2f} totalR={R.sum():.2f} maxDD_R={dd:.2f}")
    for a in sorted({r['asset'] for r in rows}):
        Ra = np.array([r["R"] for r in rows if r["asset"] == a])
        print(f"  {a}: n={len(Ra)} sumR={Ra.sum():.2f}")
    ok = len(R) >= 60 and days >= 20 and pf >= 1.3 and dd >= -10
    print("VERDICT:", "CANDIDATE (weak evidence)" if ok else ("IN PROGRESS" if len(R) < 60 or days < 20 else "DROP"))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        START = sys.argv[1]
    main()
