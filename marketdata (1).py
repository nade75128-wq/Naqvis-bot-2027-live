"""Market data: Binance (crypto), Twelve Data (forex), demo and pasted prices.
Every function returns [{'t': ms, 'c': close}] oldest -> newest, 5-minute candles."""
import datetime as dt
import json
import math
import random
import re
import time
import urllib.parse
import urllib.request

STEP = 300_000  # 5 minutes in ms (default)
STEPS = {"1m": 60_000, "5m": 300_000, "15m": 900_000}

PAIRS = [{"name": n, "type": "fx", "sym": n} for n in ("EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "EUR/GBP", "USD/CHF", "NZD/USD", "EUR/JPY", "GBP/JPY")] + [
    {"name": n, "type": "crypto", "sym": n.replace("/", "")}
    for n in ("BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", "SOL/USDT", "LTC/USDT")]

class DataError(Exception):
    pass

def find_pair(name):
    for p in PAIRS:
        if p["name"] == name:
            return p
    raise DataError(f"Unknown pair: {name}")

def _get_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; signal-desk/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except Exception as e:
        raise DataError(f"Data source error: {e}") from e

def demo(k=0, n=348, now_ms=None, step=STEP):
    now_ms = now_ms or int(time.time() * 1000)
    base = now_ms // step * step
    sc = (step / STEP) ** 0.5
    rnd = random.Random(1000 + k * 77 + now_ms // 86_400_000)
    p, d, rows = 1 + k * 0.2, 0.0, []
    for i in range(n):
        if i % 40 == 0:
            d = (rnd.random() - .5) * 0.0004
        p += (d + (rnd.random() - .5) * 0.0009 + math.sin(i / 9) * 0.00012) * sc
        rows.append({"t": base - (n - 1 - i) * step, "c": p})
    return rows

def parse_closes(text):
    """One close price per line (commas/spaces also fine), oldest first."""
    out = []
    for tok in re.split(r"[\s,;]+", text or ""):
        try:
            out.append(float(tok))
        except ValueError:
            pass
    return out

def from_closes(closes, now_ms=None):
    closes = [float(x) for x in closes]
    if len(closes) < 120:
        raise DataError(f"Kam az kam 120 prices chahiye, abhi {len(closes)} hain.")
    base = (now_ms or int(time.time() * 1000)) // STEP * STEP
    return [{"t": base - (len(closes) - 1 - i) * STEP, "c": c} for i, c in enumerate(closes)]

def binance(sym, interval="5m"):
    q = urllib.parse.urlencode({"symbol": sym, "interval": interval, "limit": 400})
    j = _get_json("https://data-api.binance.vision/api/v3/klines?" + q)
    return [{"t": int(k[0]), "c": float(k[4])} for k in j]

def twelve(sym, key, interval="5m"):
    if not key:
        raise DataError("Forex ke liye TWELVE_API_KEY chahiye (free key: twelvedata.com). Crypto ko key nahi chahiye.")
    q = urllib.parse.urlencode({"symbol": sym, "interval": interval.replace("m", "min"), "outputsize": 400, "apikey": key})
    j = _get_json("https://api.twelvedata.com/time_series?" + q)
    if j.get("status") == "error":
        raise DataError(j.get("message", "Twelve Data error"))
    rows = []
    for v in reversed(j["values"]):
        t = dt.datetime.fromisoformat(v["datetime"]).replace(tzinfo=dt.timezone.utc)
        rows.append({"t": int(t.timestamp() * 1000), "c": float(v["close"])})
    return rows

def yahoo(name, interval="5m"):
    """Free forex candles without a key (unofficial Yahoo endpoint; can occasionally be blocked)."""
    rng = {"1m": "1d", "5m": "5d", "15m": "1mo"}[interval]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{name.replace('/', '')}=X?interval={interval}&range={rng}"
    try:
        r = _get_json(url)["chart"]["result"][0]
        rows = [{"t": int(t) * 1000, "c": float(c)} for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None]
    except (KeyError, IndexError, TypeError):
        raise DataError("Forex data nahi mila (market band ho sakta hai).")
    return rows[-400:]

def get_rows(pair_name, source="live", twelve_key="", interval="5m"):
    p = find_pair(pair_name)
    step = STEPS[interval]
    if source == "demo":
        return demo(PAIRS.index(p), step=step)
    if p["type"] == "crypto":
        rows = binance(p["sym"], interval)
    elif twelve_key:
        try:
            rows = twelve(p["sym"], twelve_key, interval)
        except DataError:
            rows = yahoo(pair_name, interval)
    else:
        rows = yahoo(pair_name, interval)
    now = int(time.time() * 1000)
    return [r for r in rows if r["t"] + step <= now]  # closed candles only: signals never repaint
