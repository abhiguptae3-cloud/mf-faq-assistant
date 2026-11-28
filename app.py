"""app.py - the web page. Run with:  streamlit run app.py"""
import html
from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parent
st.set_page_config(page_title="Mutual Fund FAQ", page_icon="💬", layout="centered")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{
  --g1:#00d09c; --g2:#00805f; --ink:#0f172a; --muted:#64748b; --bg:#f6f8fb; --card:#ffffff;
  --line:#e2e8f0; --chip:#eef2f7; --amber:#f59e0b; --amberbg:#fffbeb; --red:#ef4444; --redbg:#fef2f2;
  --grey:#94a3b8; --greybg:#f8fafc; --user:#0f172a; --usertxt:#ffffff;
}
@media (prefers-color-scheme: dark){
  .tag{color:#5eead4 !important;} .refuse .tag{color:#fbbf24 !important;} .warn .tag{color:#fca5a5 !important;}
  div.stButton > button:hover{color:#5eead4;}
  :root{ --ink:#e8edf5; --muted:#94a3b8; --bg:#0b1220; --card:#111a2c; --line:#22304a; --chip:#17233a;
         --amberbg:#2a2210; --redbg:#2b1416; --greybg:#131c2e; --user:#00d09c; --usertxt:#04251d; }
}
html, body, [class*="css"], .stApp {font-family:'Inter',system-ui,sans-serif;}
.stApp {background: var(--bg);}
#MainMenu, footer, header {visibility:hidden;}
.block-container {max-width:780px; padding:1.6rem 1rem 6rem;}

.hero{position:relative; overflow:hidden; border-radius:22px; padding:30px 28px 26px; color:#fff;
  background: radial-gradient(900px 300px at 100% -20%, rgba(0,208,156,.55), transparent 60%),
              linear-gradient(135deg,#0b2545 0%,#0e5a4a 100%);
  box-shadow:0 10px 30px rgba(11,37,69,.25);}
.hero .brand{display:flex; align-items:center; gap:10px; font-weight:700; font-size:.95rem; opacity:.95;}
.hero .logo{width:34px; height:34px; border-radius:10px; background:linear-gradient(135deg,var(--g1),#009e78);
  display:flex; align-items:center; justify-content:center; font-size:18px;}
.hero h1{margin:16px 0 8px; font-size:2.05rem; line-height:1.15; font-weight:800; color:#fff; letter-spacing:-.5px;}
.hero p{margin:0; max-width:560px; font-size:1rem; line-height:1.55; color:rgba(255,255,255,.88);}
.pills{display:flex; flex-wrap:wrap; gap:8px; margin-top:18px;}
.pill{background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.28); padding:6px 12px;
  border-radius:999px; font-size:.8rem; font-weight:600; color:#fff;}
.pill.main{background:#fff; color:#0b2545; border-color:#fff;}

.sec{margin:26px 2px 10px; font-size:.74rem; font-weight:700; letter-spacing:.9px; text-transform:uppercase; color:var(--muted);}
.chips{display:flex; flex-wrap:wrap; gap:8px;}
.chip{background:var(--card); border:1px solid var(--line); color:var(--ink); padding:7px 14px;
  border-radius:999px; font-size:.85rem; font-weight:600;}
.chip i{font-style:normal; color:var(--g2); margin-right:6px;}

div.stButton > button{border-radius:16px; border:1px solid var(--line); background:var(--card); color:var(--ink);
  min-height:84px; padding:14px; text-align:left; font-size:.9rem; font-weight:600; line-height:1.35;
  white-space:normal; box-shadow:0 1px 2px rgba(15,23,42,.05); transition:all .15s ease;}
div.stButton > button:hover{border-color:var(--g1); color:var(--g2); transform:translateY(-2px);
  box-shadow:0 8px 18px rgba(0,208,156,.15);}
div.stButton > button p, div.stButton > button div{font-weight:600; white-space:normal !important; overflow:visible !important; text-overflow:clip !important; text-align:left;}
div.stButton > button{justify-content:flex-start;}

.chat{display:flex; flex-direction:column; gap:6px; margin-top:6px;}
.q{align-self:flex-end; max-width:86%; background:var(--user); color:var(--usertxt); padding:11px 16px;
  border-radius:18px 18px 4px 18px; font-weight:500; font-size:.97rem; margin-top:14px;}
.a{align-self:flex-start; width:100%; background:var(--card); border:1px solid var(--line);
  border-left:5px solid var(--g1); border-radius:6px 18px 18px 18px; padding:16px 18px;
  box-shadow:0 2px 8px rgba(15,23,42,.05); color:var(--ink);}
.a.refuse{border-left-color:var(--amber); background:var(--amberbg);}
.a.warn{border-left-color:var(--red); background:var(--redbg);}
.a.info{border-left-color:var(--grey); background:var(--greybg);}
.tag{display:inline-block; font-size:.68rem; font-weight:800; letter-spacing:.8px; text-transform:uppercase;
  padding:3px 9px; border-radius:6px; margin-bottom:9px; background:rgba(0,208,156,.14); color:var(--g2);}
.refuse .tag{background:rgba(245,158,11,.18); color:#b45309;}
.warn .tag{background:rgba(239,68,68,.15); color:#b91c1c;}
.info .tag{background:rgba(148,163,184,.2); color:var(--muted);}
.a p{margin:0; line-height:1.6; font-size:1.02rem; color:var(--ink);}
.meta{margin-top:14px; display:flex; flex-wrap:wrap; gap:8px; align-items:center;}
.src{display:inline-flex; align-items:center; gap:6px; background:var(--g2); color:#fff !important; text-decoration:none !important;
  font-size:.8rem; font-weight:700; padding:6px 12px; border-radius:999px;}
.src:hover{background:#006b50;}
.upd{font-size:.78rem; color:var(--muted); background:var(--chip); padding:5px 11px; border-radius:999px;}

.foot{margin-top:34px; padding:14px 16px; border-radius:14px; background:var(--card); border:1px solid var(--line);
  font-size:.78rem; line-height:1.55; color:var(--muted);}
.foot b{color:var(--ink);}
[data-testid="stChatInput"]{border-radius:16px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Setting up the search index (first run only)...")
def prepare():
    """On a fresh machine (e.g. Streamlit Cloud) build the index from the saved sources."""
    import ingest
    if not (BASE / "data" / "chroma").exists():
        rows = ingest.load_sources()
        chunks, _ = ingest.build_chunks(rows)
        ingest.build_index(chunks)
    return True


prepare()
import answer  # noqa: E402

st.markdown(
    '<div class="hero"><div class="brand"><div class="logo">💬</div>Mutual Fund FAQ</div>'
    "<h1>Quick, sourced facts about HDFC mutual funds.</h1>"
    "<p>Ask about expense ratio, exit load, minimum SIP, ELSS lock-in, riskometer, benchmark "
    "or how to download your statements. Every answer comes from official pages.</p>"
    '<div class="pills"><span class="pill main">Facts-only. No investment advice.</span>'
    '<span class="pill">3 schemes</span><span class="pill">18 official sources</span>'
    '<span class="pill">1 source link per answer</span></div></div>',
    unsafe_allow_html=True,
)

st.markdown('<div class="sec">Schemes covered</div><div class="chips">'
            '<span class="chip"><i>●</i>HDFC Large Cap Fund</span>'
            '<span class="chip"><i>●</i>HDFC Flexi Cap Fund</span>'
            '<span class="chip"><i>●</i>HDFC ELSS Tax Saver</span></div>', unsafe_allow_html=True)

EXAMPLES = [
    "What is the exit load of HDFC Large Cap Fund?",
    "What is the lock-in period of HDFC ELSS Tax Saver?",
    "How do I download my capital gains statement?",
]
st.markdown('<div class="sec">Try an example</div>', unsafe_allow_html=True)
cols = st.columns(3)
clicked = None
for i, (col, ex) in enumerate(zip(cols, EXAMPLES)):
    if col.button(ex, key=f"ex{i}", use_container_width=True):
        clicked = ex

if "history" not in st.session_state:
    st.session_state.history = []

typed = st.chat_input("Ask a factual question, e.g. minimum SIP for HDFC Flexi Cap Fund")
question = clicked or typed
if question:
    with st.spinner("Looking it up..."):
        st.session_state.history.append((question, answer.ask(question)))
    st.session_state.history = st.session_state.history[-6:]

TAGS = {"answer": ("", "Fact from official source"), "advice": ("refuse", "Can't give advice"),
        "performance": ("refuse", "Returns not covered"), "pii": ("warn", "Keep it private"),
        "not_found": ("info", "Not in my sources"), "error": ("info", "Try again"),
        "empty": ("info", "Ask a question")}

if st.session_state.history:
    st.markdown('<div class="sec">Conversation</div>', unsafe_allow_html=True)
    parts = ['<div class="chat">']
    for q, r in st.session_state.history:
        css, tag = TAGS.get(r["kind"], ("info", ""))
        meta = ""
        if r["link"]:
            label = "Official page" if r["kind"] in ("advice", "performance", "not_found") else "View source"
            meta += f'<a class="src" href="{html.escape(r["link"])}" target="_blank">{label} ↗</a>'
        if r["updated"]:
            meta += f'<span class="upd">Last updated from sources: {html.escape(r["updated"])}</span>'
        parts.append(f'<div class="q">{html.escape(q)}</div>'
                     f'<div class="a {css}"><span class="tag">{tag}</span>'
                     f'<p>{html.escape(r["answer"])}</p><div class="meta">{meta}</div></div>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)

st.markdown(
    '<div class="foot"><b>Facts-only. No investment advice.</b> Information comes from official HDFC '
    "Mutual Fund, SEBI and AMFI pages and may be out of date. This tool does not recommend or compare "
    "funds or state returns, and never asks for personal details (PAN, Aadhaar, phone, email, OTP). "
    "Mutual fund investments are subject to market risks; read all scheme-related documents carefully.</div>",
    unsafe_allow_html=True,
)
