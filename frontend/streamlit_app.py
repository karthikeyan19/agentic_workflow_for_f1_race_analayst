import os

import requests
import streamlit as st


st.set_page_config(
    page_title="F1 Race Intelligence",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
:root { --f1-red:#e10600; --carbon:#15151e; --panel:#1f1f2a; --muted:#9ea0ad; }
.stApp { background: linear-gradient(135deg, #0b0b10 0%, #15151e 72%, #201018 100%); color:#f5f5f7; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { right: 1rem; }
.block-container { max-width: 1280px; padding-top: 2rem; padding-bottom: 3rem; }
.hero { border-left: 5px solid var(--f1-red); padding: 0.6rem 1.25rem 0.8rem; margin-bottom: 1.2rem; background: linear-gradient(90deg, rgba(225,6,0,.12), transparent); }
.hero h1 { margin:0; font-size:2.35rem; letter-spacing:-1px; }
.hero p { margin:.25rem 0 0; color:var(--muted); }
[data-testid="stSidebar"] { background: #111118; border-right:1px solid #292936; }
[data-testid="stSidebar"] * { color:#f5f5f7; }
[data-testid="stForm"] { background:var(--panel); border:1px solid #343443; border-radius:18px; padding:1.25rem; box-shadow:0 16px 40px rgba(0,0,0,.22); }
[data-testid="stMetric"] { background:var(--panel); border:1px solid #343443; border-radius:14px; padding:.85rem 1rem; }
[data-testid="stMetricValue"] { color:#ffffff; font-size:1.75rem; font-weight:800; }
[data-testid="stMetricLabel"] { color:#bfc1cc; font-size:.82rem; }
[data-testid="stExpander"] { background:var(--panel); border:1px solid #343443; border-radius:12px; }
.stButton button, [data-testid="stFormSubmitButton"] button { background:var(--f1-red); color:white; border:0; border-radius:8px; height:46px; font-weight:800; letter-spacing:.2px; }
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover { background:#ff1d13; border:0; color:white; }
[data-baseweb="input"], [data-baseweb="textarea"] { background:#111118 !important; border-radius:8px !important; }
.answer-card { background:var(--panel); border:1px solid #343443; border-radius:16px; padding:1.35rem 1.5rem; line-height:1.65; }
.status-ok { color:#52d3a0; font-weight:700; } .status-warn { color:#ffb454; font-weight:700; }
.small-label { color:var(--muted); font-size:.78rem; text-transform:uppercase; letter-spacing:1.2px; }
hr { border-color:#343443; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🏁 F1\n### Race Intelligence")
    st.caption("Historical evidence workspace")
    st.divider()
    api_base = st.text_input("API endpoint", value=os.getenv("API_BASE_URL", "http://localhost:8000"), help="FastAPI analysis service")
    st.markdown('<p class="small-label">Data coverage</p>', unsafe_allow_html=True)
    st.write("**Seasons:** 2018–2035")
    st.write("**Sources:** FastF1 timing, track status and race control")
    st.divider()
    st.caption("Correlations are estimates, not proven team intent.")

st.markdown("""
<div class="hero">
  <h1>Race Strategy Analyst</h1>
  <p>Evidence-first analysis • Historical pace • Tyre stints • Pit windows • Circuit history</p>
</div>
""", unsafe_allow_html=True)

m1, m2, m3 = st.columns(3)
m1.metric("Analysis mode", "Evidence-first")
m2.metric("Retry limit", "0–3 rounds")
m3.metric("Circuit history", "Previous 5 races")

st.write("")
with st.form("race_analysis", clear_on_submit=False):
    c1, c2 = st.columns([1, 2])
    season = c1.number_input("Season", min_value=2018, max_value=2035, value=2024, step=1)
    grand_prix = c2.text_input("Grand Prix", value="Monaco", placeholder="e.g. Monaco, Bahrain, Great Britain")
    question = st.text_area(
        "Strategy question",
        value="How did tyre degradation and pit-stop timing affect the race?",
        height=100,
    )
    d1, d2 = st.columns([2, 1])
    drivers = d1.text_input("Drivers", placeholder="LEC, VER — leave blank for all drivers")
    retries = d2.slider("Maximum retry rounds", 0, 3, 2)
    submitted = st.form_submit_button("Run race analysis", type="primary", use_container_width=True)

if submitted:
    payload = {
        "season": int(season),
        "grand_prix": grand_prix.strip(),
        "question": question,
        "drivers": [x.strip().upper() for x in drivers.split(",") if x.strip()],
        "max_retries": retries,
    }

    try:
        with st.status("Loading race evidence…", expanded=True) as status:
            st.write("Connecting to FastF1")
            st.write("Loading current race timing")
            st.write("Calculating previous-circuit event history")
            st.write("Running specialist and critic workflow")
            response = requests.post(api_base.rstrip("/") + "/analyze", json=payload, timeout=600)
            response.raise_for_status()
            result = response.json()
            status.update(label="Analysis complete", state="complete", expanded=False)

        st.write("")
        st.subheader(result.get("title", "Analysis"))

        validation = result.get("validation", {})
        evidence = result.get("evidence", {})
        history = evidence.get("circuit_history", {})

        h1, h2, h3, h4 = st.columns(4)
        h1.metric("Available laps", evidence.get("data_quality", {}).get("lap_rows", "—"))
        h2.metric("Retry rounds", validation.get("retry_rounds", 0))
        h3.metric("Selected drivers", len(payload["drivers"]) if payload["drivers"] else "All")
        h4.metric("Validation", "PASSED" if validation.get("passed") else "LIMITED")

        st.write("")
        tabs = st.tabs(["Race report", "Circuit history", "Evidence", "Critique", "Validation"])

        with tabs[0]:
            st.markdown('<div class="answer-card">' + result.get("answer", "No report generated.").replace("\n", "<br>") + '</div>', unsafe_allow_html=True)
            st.info(result.get("disclaimer", "Independent historical analysis, not official team data."))

        with tabs[1]:
            sc = history.get("safety_car_race_probability")
            vsc = history.get("virtual_safety_car_race_probability")
            rf = history.get("red_flag_race_probability")
            c1, c2, c3 = st.columns(3)
            c1.metric("Safety Car", "Unavailable" if sc is None else f"{sc:.1%}")
            c2.metric("Virtual Safety Car", "Unavailable" if vsc is None else f"{vsc:.1%}")
            c3.metric("Red Flag", "Unavailable" if rf is None else f"{rf:.1%}")
            st.caption(f"Based on {history.get('available_race_count', 0)} available races: {history.get('requested_seasons', [])}")
            st.json(history)

        with tabs[2]:
            st.json(evidence)

        with tabs[3]:
            st.json(result.get("critique", {}))

        with tabs[4]:
            if validation.get("passed"):
                st.success("Validation passed")
            else:
                st.warning("Validation limitations remain")
            st.json(validation)

    except requests.RequestException as exc:
        st.error(f"API request failed: {exc}")
