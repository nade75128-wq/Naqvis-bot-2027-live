"""Multi-timeframe confluence engine: entry timeframe + higher 'trend' timeframe, with a self-backtest."""
import bisect
import time

from core import calc

W = {"trend": 1.5, "macd": 1.0, "rsi": 1.0, "boll": 1.0, "stoch": 1.0, "mom": 0.5, "htf_trend": 1.5, "htf_rsi": 0.5}
LABELS = {"trend": "EMA 9/21 trend", "macd": "MACD momentum", "rsi": "RSI", "boll": "Bollinger", "stoch": "Stochastic",
          "mom": "3-candle momentum", "htf_trend": "Higher-TF trend", "htf_rsi": "Higher-TF RSI"}

def plan(expiry_s):
    """(entry timeframe, trend timeframe) for an expiry in seconds."""
    return ("1m", "5m") if expiry_s <= 180 else ("5m", "15m")

def votes_at(E, c, i, T=None, j=-1):
    sg = lambda x: 1 if x > 0 else -1 if x < 0 else 0
    v = {"trend": sg(E["e9"][i] - E["e21"][i]), "macd": 1 if E["hist"][i] > E["hist"][i - 1] else -1,
         "rsi": 1 if E["rsi"][i] < 30 else -1 if E["rsi"][i] > 70 else 0,
         "boll": 1 if c[i] < E["bl"][i] else -1 if c[i] > E["bu"][i] else 0,
         "stoch": 1 if E["st"][i] < 20 else -1 if E["st"][i] > 80 else 0, "mom": sg(c[i] - c[i - 3])}
    if T is not None and j >= 21:
        v["htf_trend"] = sg(T["e9"][j] - T["e21"][j])
        v["htf_rsi"] = 1 if T["rsi"][j] > 55 else -1 if T["rsi"][j] < 45 else 0
    return v

def decide(v, c, i):
    s, mx = sum(v[k] * W[k] for k in v), sum(W[k] for k in v)
    d = 1 if s > 0 else -1 if s < 0 else (v.get("htf_trend") or v["mom"] or (1 if c[i] >= c[i - 1] else -1))
    return d, s, mx

def analyze(entry_rows, trend_rows, expiry_s, entry_step, trend_step, now_ms=None, check_stale=True):
    n = len(entry_rows)
    if n < 60:
        raise ValueError("Kam az kam 60 candles chahiye.")
    c, times = [r["c"] for r in entry_rows], [r["t"] for r in entry_rows]
    E, T, tt = calc(c), None, None
    if trend_rows and len(trend_rows) >= 60:
        T, tt = calc([r["c"] for r in trend_rows]), [r["t"] for r in trend_rows]

    def at(i):
        j = bisect.bisect_right(tt, times[i] + entry_step - trend_step) - 1 if T else -1  # latest closed trend candle
        return decide(votes_at(E, c, i, T, j), c, i), votes_at(E, c, i, T, j)

    (d, s, mx), v = at(n - 1)
    strength = round(abs(s) / mx * 100)
    h = max(1, round(expiry_s * 1000 / entry_step))
    hist = []
    for i in range(max(30, n - 250 - h), n - h):
        (di, si, mi), _ = at(i)
        diff = c[i + h] - c[i]
        if diff != 0:
            hist.append((round(abs(si) / mi * 100), diff * di > 0))
    ge = [w for st, w in hist if st >= strength]
    now_ms = now_ms or int(time.time() * 1000)
    age = now_ms - (times[-1] + entry_step)
    return {
        "direction": "CALL" if d > 0 else "PUT", "strength": strength,
        "grade": "Strong" if strength >= 60 else "Medium" if strength >= 35 else "Weak",
        "reasons": [{"label": LABELS[k], "vote": v[k]} for k in v], "price": c[-1], "t": times[-1],
        "age_s": age / 1000, "stale": bool(check_stale and age > 4 * entry_step + 120_000),
        "trend_used": T is not None, "approx": expiry_s * 1000 < entry_step,
        "bt_n": len(hist), "bt_hit": sum(w for _, w in hist) / len(hist) if hist else None,
        "bt_ge_n": len(ge), "bt_ge_hit": sum(ge) / len(ge) if ge else None,
        "series": {"t": times[-60:], "close": c[-60:]},
    }
