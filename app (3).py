"""AURUM Forex Signal Suite (luxury Streamlit UI). Run:  streamlit run app.py"""
import datetime as dt
import os
import time

import plotly.graph_objects as go
import streamlit as st

import engine
import marketdata as md

st.set_page_config(page_title="AURUM Signals", page_icon="✦", layout="centered")

def secret(name):
    try:
        return str(st.secrets[name])
    except Exception:
        return os.getenv(name, "")

TWELVE = secret("TWELVE_API_KEY")
EXPIRY = {"5s": 5, "15s": 15, "30s": 30, "1m": 60, "2m": 120, "3m": 180, "5m": 300, "10m": 600, "15m": 900}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Inter:wght@400;600&display=swap');
:root{color-scheme:dark;--gold:#d4af37;--gold2:#f3e2a0;--up:#19c37d;--dn:#ef4b5f;--mut:#9a937c}
.stApp{background:radial-gradient(900px 500px at 15% -10%,#1d1736 0%,transparent 60%),radial-gradient(800px 500px at 100% 0%,#14302b 0%,transparent 55%),#07090f;color:#eae6d8;font-family:Inter,system-ui,sans-serif}
[data-testid="stHeader"]{background:transparent}#MainMenu,footer{visibility:hidden}
.block-container{max-width:720px;padding-top:1rem}
[data-testid="stWidgetLabel"] p,label,.stRadio p{color:#cfc7a8!important}
div[data-baseweb="select"]>div{background:#10141f!important;border-color:#3a3320!important;color:#eae6d8!important}
.brand{text-align:center;font-family:'Cormorant Garamond',serif;font-weight:700;letter-spacing:.38em;font-size:36px;background:linear-gradient(90deg,#b8902b,#f3e2a0,#b8902b);-webkit-background-clip:text;background-clip:text;color:transparent;margin-top:6px}
.tag{text-align:center;color:var(--mut);font-size:11px;letter-spacing:.28em;text-transform:uppercase;margin-bottom:18px}
.stButton>button{width:100%;padding:16px;border-radius:14px;border:1px solid var(--gold);background:linear-gradient(135deg,#b8902b,#f3e2a0 50%,#b8902b);color:#1a1405;font-weight:700;letter-spacing:.14em;font-size:17px;box-shadow:0 10px 40px rgba(212,175,55,.25)}
.stButton>button:hover{filter:brightness(1.08);color:#1a1405;border-color:var(--gold2)}
.sig{border-radius:24px;padding:24px 18px;text-align:center;border:1px solid rgba(212,175,55,.3);background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.015));margin-top:14px}
.sig.up{box-shadow:0 0 0 1px rgba(25,195,125,.55),0 20px 80px rgba(25,195,125,.2)}
.sig.dn{box-shadow:0 0 0 1px rgba(239,75,95,.55),0 20px 80px rgba(239,75,95,.2)}
.sig.na{box-shadow:0 20px 60px rgba(0,0,0,.4)}
.lbl{font-size:11px;letter-spacing:.35em;color:var(--mut)}
.dir{font-family:'Cormorant Garamond',serif;font-size:68px;font-weight:700;line-height:1.05;margin:4px 0}
.up .dir{color:var(--up)}.dn .dir{color:var(--dn)}.na .dir{color:var(--gold2);font-size:34px}
.sub{color:#cfc7a8;font-size:14px}
.ring{--p:50;width:116px;height:116px;border-radius:50%;margin:16px auto 6px;display:grid;place-items:center;background:conic-gradient(var(--gold) calc(var(--p)*1%),rgba(255,255,255,.09) 0)}
.ring>div{width:90px;height:90px;border-radius:50%;background:#0b0e16;display:grid;place-items:center;font-size:25px;font-weight:700;color:var(--gold2)}
.chips{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-top:12px}
.chip{font-size:12px;padding:5px 11px;border-radius:999px;border:1px solid rgba(255,255,255,.12);color:var(--mut)}
.chip.u{color:var(--up);border-color:rgba(25,195,125,.45)}.chip.d{color:var(--dn);border-color:rgba(239,75,95,.45)}
.note{font-size:12px;color:var(--mut);margin-top:12px;line-height:1.55}
.clock{text-align:center;color:var(--gold2);letter-spacing:.08em;font-size:14px;margin:12px 0 4px;font-variant-numeric:tabular-nums}
table.h{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}
table.h td,table.h th{padding:8px 4px;border-bottom:1px solid rgba(255,255,255,.08);text-align:left;color:#cfc7a8}
table.h th{color:var(--mut);font-weight:600;font-size:11px;letter-spacing:.14em}
.u{color:var(--up)}.d{color:var(--dn)}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)
st.markdown('<div class="brand">AURUM</div><div class="tag">Forex Signal Suite</div>', unsafe_allow_html=True)

@st.cache_data(ttl=20, show_spinner=False)
def load(pair, source, key, interval):
    return md.get_rows(pair, source, key, interval)

def hhmm(t):
    return dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).strftime("%H:%M:%S")

def dec(p):
    return 2 if p > 500 else 3 if p > 20 else 5

if "history" not in st.session_state:
    st.session_state["history"] = []
if "last" not in st.session_state:
    st.session_state["last"] = None

labels = {p["name"]: p["name"] + ("" if p["type"] == "fx" else " · crypto") for p in md.PAIRS}
c1, c2 = st.columns(2)
pair = c1.selectbox("Pair", list(labels), format_func=labels.get)
source = c2.radio("Data", ["Live", "Demo"], horizontal=True).lower()
exp_label = st.select_slider("Expiry / timeframe", options=list(EXPIRY), value="1m")
expiry_s = EXPIRY[exp_label]
go_btn = st.button("✦ GENERATE SIGNAL")

if go_btn:
    entry_iv, trend_iv = engine.plan(expiry_s)
    with st.spinner("Market analyse ho raha hai..."):
        try:
            er = load(pair, source, TWELVE, entry_iv)
            try:
                tr = load(pair, source, TWELVE, trend_iv)
            except md.DataError:
                tr = None
            res = engine.analyze(er, tr, expiry_s, md.STEPS[entry_iv], md.STEPS[trend_iv], check_stale=source == "live")
            res.update(pair=pair, source=source, expiry_s=expiry_s, label=exp_label, generated_at=int(time.time() * 1000),
                       entry_step=md.STEPS[entry_iv], entry_iv=entry_iv)
            st.session_state["last"] = res
            if not res["stale"]:
                st.session_state["history"].insert(0, res)
                del st.session_state["history"][15:]
        except (md.DataError, ValueError) as e:
            st.session_state["last"] = None
            st.error(f"Data load nahi hua: {e}")

@st.fragment(run_every=1)
def clock(step_ms):
    now, last, parts = time.time() * 1000, st.session_state["last"], []
    if last and not last["stale"]:
        left = int((last["generated_at"] + last["expiry_s"] * 1000 - now) / 1000)
        parts.append(f"Trade expiry {left // 60:02d}:{left % 60:02d}" if left > 0 else "Trade expiry complete")
    sec = int(((int(now) // step_ms + 1) * step_ms - now) / 1000)
    parts.append(f"Next candle close {sec // 60:02d}:{sec % 60:02d}")
    st.markdown(f'<div class="clock">{"  ·  ".join(parts)}</div>', unsafe_allow_html=True)

clock(md.STEPS[engine.plan(expiry_s)[0]])

r = st.session_state["last"]
if r:
    d = dec(r["price"])
    if r["stale"]:
        st.markdown('<div class="sig na"><div class="lbl">NO SIGNAL</div><div class="dir">MARKET CLOSED</div>'
                    f'<div class="sub">{r["pair"]}: aakhri candle {r["age_s"] / 3600:.1f} ghante purani hai.</div>'
                    '<div class="note">Forex weekend par band hota hai, purane data par signal dena ghalat hoga. '
                    'Crypto pair (24/7) chunein ya Demo se design dekhein.</div></div>', unsafe_allow_html=True)
    else:
        up = r["direction"] == "CALL"
        chips = "".join(f'<span class="chip {"u" if x["vote"] > 0 else "d" if x["vote"] < 0 else ""}">{x["label"]}</span>' for x in r["reasons"])
        bt = "Is pair par is engine ka purana record: "
        if r["bt_hit"] is None:
            bt += "kafi data nahi."
        else:
            bt += f'{r["bt_hit"] * 100:.0f}% hit rate ({r["bt_n"]} signals)'
            if r["bt_ge_n"] >= 20:
                bt += f', is strength ya zyada par {r["bt_ge_hit"] * 100:.0f}% ({r["bt_ge_n"]})'
            bt += ". Profit ke liye ~54% chahiye (85% payout)."
        warn = ""
        if r["approx"]:
            warn += "⚠ 5-30s expiry: data 1 minute se tez nahi, yeh lagbhag coin-flip hai. "
        if not r["trend_used"]:
            warn += "Higher-timeframe data nahi mila, signal sirf entry timeframe par hai. "
        if r["source"] == "demo":
            warn += "Demo data: sirf design dekhne ke liye, trade ke liye nahi. "
        st.markdown(
            f'<div class="sig {"up" if up else "dn"}"><div class="lbl">SIGNAL</div>'
            f'<div class="dir">{"▲ CALL" if up else "▼ PUT"}</div>'
            f'<div class="sub">{r["pair"]} · {r["label"]} expiry · entry {r["price"]:.{d}f}</div>'
            f'<div class="ring" style="--p:{r["strength"]}"><div>{r["strength"]}%</div></div>'
            f'<div class="sub">Signal strength · {r["grade"]}</div><div class="chips">{chips}</div>'
            f'<div class="note">Candle {hhmm(r["t"])} UTC par band hui, signal {int(r["age_s"])}s purana. '
            f'Strength jeet ka probability nahi, indicators ki ittefaq ka score hai. {bt} {warn}</div></div>',
            unsafe_allow_html=True)
        S = r["series"]
        fig = go.Figure(go.Scatter(x=[dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc) for t in S["t"]], y=S["close"],
                                   mode="lines", line=dict(color="#d4af37", width=2), fill="tozeroy", fillcolor="rgba(212,175,55,0.06)"))
        fig.update_yaxes(range=[min(S["close"]) * 0.99995, max(S["close"]) * 1.00005], gridcolor="rgba(255,255,255,.06)")
        fig.update_xaxes(gridcolor="rgba(255,255,255,.04)")
        fig.update_layout(height=220, margin=dict(l=4, r=4, t=8, b=4), paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#9a937c"), showlegend=False)
        st.plotly_chart(fig)

h = [x for x in st.session_state["history"] if not x["stale"]]
if h:
    rows = "".join(f'<tr><td>{hhmm(x["generated_at"])}</td><td>{x["pair"]}</td><td>{x["label"]}</td>'
                   f'<td class="{"u" if x["direction"] == "CALL" else "d"}">{x["direction"]}</td><td>{x["strength"]}%</td>'
                   f'<td>{x["price"]:.{dec(x["price"])}f}</td></tr>' for x in h)
    st.markdown('<div class="lbl" style="margin-top:22px">THIS SESSION</div><table class="h"><tr><th>TIME</th><th>PAIR</th><th>EXP</th>'
                f'<th>SIGNAL</th><th>STR</th><th>ENTRY</th></tr>{rows}</table>', unsafe_allow_html=True)

st.markdown('<div class="note" style="text-align:center;margin-top:26px">Educational analysis tool, financial advice nahi. '
            'Quotex / Pocket Option se connected nahi, trade aap khud lete hain. OTC pairs ka data available nahi. '
            'Koi bhi signal jeet ki guarantee nahi.</div>', unsafe_allow_html=True)
