"""
dashboard/app.py
PHOENIX Dashboard — Streamlit UI for the self-healing infrastructure system.
Now includes HITL approval, real action results, and webhook status.
Run with: streamlit run dashboard/app.py
"""

import time
import json
import os
from datetime import datetime

import streamlit as st
import requests

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PHOENIX — Self-Healing AI",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Orbitron:wght@700;900&family=Inter:wght@300;400;600&display=swap');

/* Global */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #0a0e1a;
    color: #e0e6f0;
}

.stApp { background-color: #0a0e1a; }

/* Header */
.phoenix-header {
    background: linear-gradient(135deg, #0f1729 0%, #1a0a2e 50%, #0f1729 100%);
    border: 1px solid #2a3a6a;
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 24px;
    position: relative;
    overflow: hidden;
}
.phoenix-header::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle at 60% 40%, rgba(255,100,30,0.07) 0%, transparent 60%);
    pointer-events: none;
}
.phoenix-title {
    font-family: 'Orbitron', monospace;
    font-size: 2.6rem;
    font-weight: 900;
    background: linear-gradient(90deg, #ff6a1a, #ff9a4a, #ffcc55);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: 4px;
    margin: 0;
}
.phoenix-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: #6a85c0;
    letter-spacing: 3px;
    text-transform: uppercase;
    margin-top: 4px;
}

/* Live indicator */
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}
.live-dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #4cc99b;
    animation: pulse 1.5s ease-in-out infinite;
    margin-right: 8px;
    vertical-align: middle;
}
.live-badge {
    display: inline-flex;
    align-items: center;
    padding: 6px 16px;
    border-radius: 20px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    background: rgba(76,201,155,0.12);
    color: #4cc99b;
    border: 1px solid #2a9d8f55;
}

/* Stat cards */
.stat-card {
    background: linear-gradient(145deg, #111827, #0d1420);
    border: 1px solid #1e2d4a;
    border-radius: 10px;
    padding: 14px 16px;
    text-align: center;
}
.stat-value {
    font-family: 'Orbitron', monospace;
    font-size: 1.5rem;
    font-weight: 700;
    color: #ff9a4a;
}
.stat-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #6a85c0;
    margin-top: 2px;
}

/* Metric cards */
.metric-card {
    background: linear-gradient(145deg, #111827, #0d1420);
    border: 1px solid #1e2d4a;
    border-radius: 12px;
    padding: 16px 20px;
    text-align: center;
    transition: border-color 0.3s;
}
.metric-card.alert { border-color: #e63946; box-shadow: 0 0 16px rgba(230,57,70,0.2); }
.metric-card.warning { border-color: #f4a261; box-shadow: 0 0 16px rgba(244,162,97,0.15); }
.metric-card.normal { border-color: #2a9d8f; }
.metric-value {
    font-family: 'Orbitron', monospace;
    font-size: 1.9rem;
    font-weight: 700;
    margin: 4px 0;
}
.metric-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #6a85c0;
}
.metric-source {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    letter-spacing: 1px;
    padding: 2px 8px;
    border-radius: 10px;
    display: inline-block;
    margin-top: 4px;
}
.source-live { background: rgba(76,201,155,0.15); color: #4cc99b; border: 1px solid #2a9d8f44; }
.source-injected { background: rgba(230,57,70,0.15); color: #ff6b7a; border: 1px solid #e6394644; }

/* Status badge */
.status-badge {
    display: inline-block;
    padding: 5px 14px;
    border-radius: 20px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}
.badge-critical { background: rgba(230,57,70,0.2); color: #ff6b7a; border: 1px solid #e63946; }
.badge-high { background: rgba(244,162,97,0.2); color: #f4a261; border: 1px solid #f4a261; }
.badge-medium { background: rgba(255,204,85,0.15); color: #ffcc55; border: 1px solid #ffcc55; }
.badge-normal { background: rgba(42,157,143,0.2); color: #2a9d8f; border: 1px solid #2a9d8f; }
.badge-recovered { background: rgba(76,201,155,0.2); color: #4cc99b; border: 1px solid #4cc99b; }
.badge-awaiting { background: rgba(255,204,85,0.2); color: #ffcc55; border: 1px solid #ffcc5588; }

/* Agent cards */
.agent-card {
    background: #111827;
    border: 1px solid #1e2d4a;
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 16px;
}
.agent-title {
    font-family: 'Orbitron', monospace;
    font-size: 0.75rem;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #ff9a4a;
    margin-bottom: 10px;
}
.agent-content { font-size: 0.9rem; line-height: 1.65; color: #c5d0e8; }

/* Timeline */
.timeline-event {
    display: flex;
    gap: 16px;
    padding: 12px 0;
    border-bottom: 1px solid #1a2540;
    align-items: flex-start;
}
.timeline-icon { font-size: 1.3rem; min-width: 28px; }
.timeline-ts {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #6a85c0;
    min-width: 70px;
    padding-top: 2px;
}
.timeline-body {}
.timeline-event-title { font-weight: 600; font-size: 0.88rem; color: #e0e6f0; }
.timeline-detail { font-size: 0.78rem; color: #7a90b8; margin-top: 2px; font-family: 'JetBrains Mono', monospace; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0d1220;
    border-right: 1px solid #1e2d4a;
}

/* Buttons */
.stButton>button {
    background: linear-gradient(135deg, #ff6a1a, #e05010);
    color: white;
    border: none;
    border-radius: 8px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    letter-spacing: 2px;
    text-transform: uppercase;
    padding: 10px 24px;
    transition: all 0.2s;
}
.stButton>button:hover {
    background: linear-gradient(135deg, #ff8a3a, #ff6a1a);
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(255,106,26,0.3);
}

/* Section headers */
.section-header {
    font-family: 'Orbitron', monospace;
    font-size: 0.8rem;
    letter-spacing: 4px;
    text-transform: uppercase;
    color: #4a6aaa;
    border-bottom: 1px solid #1e2d4a;
    padding-bottom: 8px;
    margin: 24px 0 16px;
}

/* Solution cards */
.solution-card {
    background: linear-gradient(145deg, #0f1a2e, #111827);
    border: 1px solid #1e2d4a;
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 12px;
    transition: border-color 0.2s;
}
.solution-card.selected { border-color: #ff6a1a; box-shadow: 0 0 20px rgba(255,106,26,0.15); }
.solution-card .sol-rank {
    font-family: 'Orbitron', monospace;
    font-size: 0.7rem;
    color: #ff9a4a;
    letter-spacing: 2px;
    margin-bottom: 6px;
}
.sol-title { font-size: 0.95rem; font-weight: 600; color: #e0e6f0; margin-bottom: 4px; }
.sol-meta { font-size: 0.75rem; color: #6a85c0; font-family: 'JetBrains Mono', monospace; }

/* History cards */
.history-card {
    background: #111827;
    border: 1px solid #1e2d4a;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 8px;
}

/* Pending approval card */
.pending-card {
    background: linear-gradient(145deg, #1a1a0a, #111827);
    border: 2px solid #ffcc5566;
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 16px;
    position: relative;
    overflow: hidden;
}
.pending-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #ffcc55, #f4a261, #ffcc55);
}

.footer-bar {
    text-align: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    color: #2a3a5a;
    letter-spacing: 3px;
    padding: 24px 0 8px;
}
</style>
""", unsafe_allow_html=True)

# ── Helper: call the API ──────────────────────────────────────────────────────
API_BASE = "http://localhost:8000"

def fetch_llm_status() -> dict | None:
    try:
        r = requests.get(f"{API_BASE}/llm/status", timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def fetch_latest() -> dict | None:
    try:
        r = requests.get(f"{API_BASE}/monitor/latest", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

def fetch_status() -> dict | None:
    try:
        r = requests.get(f"{API_BASE}/monitor/status", timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

def fetch_history(limit: int = 10) -> dict | None:
    try:
        r = requests.get(f"{API_BASE}/monitor/history?limit={limit}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

def fetch_pending() -> dict | None:
    try:
        r = requests.get(f"{API_BASE}/monitor/pending", timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

def approve_incident(incident_id: str) -> dict | None:
    try:
        r = requests.post(f"{API_BASE}/monitor/approve/{incident_id}", timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"❌ Approval failed: {e}")
        return None

def fetch_report_ondemand(force_anomaly: bool = False) -> dict | None:
    try:
        endpoint = f"{API_BASE}/monitor/anomaly" if force_anomaly else f"{API_BASE}/monitor"
        r = requests.get(endpoint, timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"❌ Cannot reach PHOENIX API at {API_BASE}.\n\n`{e}`")
        return None


# ── Cached V2 fetch functions (refresh every 10s, not on every rerun) ────────

@st.cache_data(ttl=10)
def fetch_logs(limit: int = 20) -> dict:
    try:
        return requests.get(f"{API_BASE}/logs?limit={limit}", timeout=3).json()
    except Exception:
        return {"logs": []}

@st.cache_data(ttl=10)
def fetch_log_errors() -> dict:
    try:
        return requests.get(f"{API_BASE}/logs/errors", timeout=3).json()
    except Exception:
        return {"total_errors": 0, "services_affected": [], "clusters": {}}

@st.cache_data(ttl=10)
def fetch_traces(limit: int = 10) -> dict:
    try:
        return requests.get(f"{API_BASE}/traces?limit={limit}", timeout=3).json()
    except Exception:
        return {"traces": [], "analysis": {}}

@st.cache_data(ttl=10)
def fetch_graph() -> dict:
    try:
        return requests.get(f"{API_BASE}/graph", timeout=3).json()
    except Exception:
        return {"nodes": [], "edges": [], "total_nodes": 0, "healthy_nodes": 0, "degraded_nodes": 0, "critical_nodes": 0}

@st.cache_data(ttl=10)
def fetch_graph_rca(node_id: str) -> dict:
    try:
        return requests.get(f"{API_BASE}/graph/root-cause/{node_id}", timeout=3).json()
    except Exception:
        return {}

@st.cache_data(ttl=10)
def fetch_chaos_types() -> dict:
    try:
        return requests.get(f"{API_BASE}/chaos/types", timeout=3).json()
    except Exception:
        return {"chaos_types": []}

@st.cache_data(ttl=5)
def fetch_chaos_history() -> dict:
    try:
        return requests.get(f"{API_BASE}/chaos/history", timeout=3).json()
    except Exception:
        return {"experiments": []}


# ── Helper: severity color ────────────────────────────────────────────────────
def severity_class(sev: str) -> str:
    return {
        "CRITICAL": "badge-critical",
        "HIGH": "badge-high",
        "MEDIUM": "badge-medium",
        "LOW": "badge-normal",
        "NONE": "badge-normal",
    }.get(sev, "badge-normal")

def metric_card_class(value, threshold) -> str:
    ratio = value / threshold
    if ratio >= 1.2: return "alert"
    if ratio >= 0.85: return "warning"
    return "normal"

def metric_color(value, threshold) -> str:
    ratio = value / threshold
    if ratio >= 1.2: return "#ff6b7a"
    if ratio >= 0.85: return "#f4a261"
    return "#4cc99b"


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="font-family: 'Orbitron', monospace; font-size: 1.1rem; 
                color: #ff9a4a; letter-spacing: 3px; padding: 16px 0 8px;">
        🔥 PHOENIX
    </div>
    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; 
                color: #4a6aaa; letter-spacing: 2px; margin-bottom: 20px;">
        SELF-HEALING INFRASTRUCTURE AI
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Get monitoring status
    status = fetch_status()

    if status and status.get("is_running"):
        st.markdown("""
        <div class="live-badge"><span class="live-dot"></span>LIVE MONITORING</div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="display: inline-block; padding: 6px 16px; border-radius: 20px;
                    font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
                    color: #f4a261; border: 1px solid #f4a261; letter-spacing: 2px;">
            ⏸ MONITORING PAUSED
        </div>
        """, unsafe_allow_html=True)

    st.markdown("")

    # Monitoring stats
    if status:
        pending_count = status.get("pending_approvals", 0)
        pending_color = "#ffcc55" if pending_count > 0 else "#4cc99b"
        st.markdown(f"""
        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem;
                    color: #6a85c0; line-height: 2;">
            Checks: <span style="color: #e0e6f0;">{status.get('total_checks', 0)}</span><br>
            Anomalies: <span style="color: #ff6b7a;">{status.get('total_anomalies', 0)}</span><br>
            Auto-Healed: <span style="color: #4cc99b;">{status.get('total_healed', 0)}</span><br>
            Pending Approval: <span style="color: {pending_color};">{pending_count}</span><br>
            Interval: <span style="color: #e0e6f0;">{status.get('interval_seconds', 15)}s</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**⚙️ Control Panel**")

    refresh_rate = st.selectbox("Dashboard refresh", ["5s", "10s", "15s", "30s"], index=1)
    refresh_seconds = int(refresh_rate.replace("s", ""))

    force_anomaly_btn = st.button("🚨 INJECT ANOMALY", use_container_width=True)

    st.markdown("---")

    # Webhook status
    from dotenv import load_dotenv
    load_dotenv()
    discord_configured = bool(os.getenv("DISCORD_WEBHOOK_URL", ""))
    slack_configured = bool(os.getenv("SLACK_WEBHOOK_URL", ""))

    st.markdown(f"""
    <div style="font-size: 0.75rem; color: #4a6aaa; line-height: 1.8;">
    <b style="color: #6a85c0;">INTEGRATIONS</b><br>
    {'🟢' if discord_configured else '⚫'} Discord {'Connected' if discord_configured else 'Not configured'}<br>
    {'🟢' if slack_configured else '⚫'} Slack {'Connected' if slack_configured else 'Not configured'}
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("""
    <div style="font-size: 0.75rem; color: #4a6aaa; line-height: 1.8;">
    <b style="color: #6a85c0;">AGENT PIPELINE</b><br>
    📊 Real Metrics (psutil)<br>
    🔍 Monitoring Agent<br>
    🧠 Diagnosis Agent<br>
    💡 Solution Agent<br>
    ⚖️ Decision Agent<br>
    🔐 HITL Gate (HIGH/CRIT)<br>
    🔧 Healing Agent<br>
    🌅 Timeline Builder
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # LLM Router Status — round-robin provider panel
    llm_status = fetch_llm_status()
    if llm_status and llm_status.get("providers"):
        active = llm_status.get("active_providers", 0)
        total = llm_status.get("total_providers", 0)
        st.markdown(f"""
        <div style="font-size: 0.75rem; color: #4a6aaa; line-height: 1.6; margin-bottom: 8px;">
        <b style="color: #6a85c0;">🔄 LLM ROUTER (ROUND-ROBIN)</b><br>
        <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.68rem;">
        Active: <span style="color: #4cc99b;">{active}</span> / {total} providers
        </span>
        </div>
        """, unsafe_allow_html=True)

        for p in llm_status["providers"]:
            p_name = p["name"]
            p_model = p["model"].split("/")[-1][:20]  # shorten model name
            p_avail = p["available"]
            credits = p["credits_remaining"]
            max_rpm = p["max_rpm"]
            total_req = p["total_requests"]
            failures = p["failures"]
            in_cooldown = p.get("in_cooldown", False)

            # Status indicator
            if in_cooldown:
                dot = "🔴"
                label = "COOLDOWN"
                label_c = "#e63946"
            elif not p_avail:
                dot = "🟡"
                label = "EXHAUSTED"
                label_c = "#ffcc55"
            else:
                dot = "🟢"
                label = "READY"
                label_c = "#4cc99b"

            # Credit bar
            bar_pct = int((credits / max(max_rpm, 1)) * 100)
            bar_color = "#4cc99b" if bar_pct > 50 else "#ffcc55" if bar_pct > 20 else "#e63946"

            st.markdown(f"""
            <div style="background: #0d1420; border: 1px solid #1e2d4a; border-radius: 8px;
                        padding: 8px 12px; margin-bottom: 6px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #e0e6f0;">
                        {dot} {p_name}
                    </span>
                    <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.58rem;
                                color: {label_c}; letter-spacing: 1px;">{label}</span>
                </div>
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.58rem; color: #6a85c0; margin-top: 3px;">
                    {p_model}
                </div>
                <div style="background: #1a2540; border-radius: 4px; height: 4px; margin-top: 5px; overflow: hidden;">
                    <div style="background: {bar_color}; width: {bar_pct}%; height: 100%; border-radius: 4px;"></div>
                </div>
                <div style="display: flex; justify-content: space-between; margin-top: 3px;
                            font-family: 'JetBrains Mono', monospace; font-size: 0.55rem; color: #4a6aaa;">
                    <span>{credits}/{max_rpm} credits</span>
                    <span>{total_req} reqs{'  ·  ' + str(failures) + ' fails' if failures else ''}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; color: #2a3a5a; letter-spacing: 2px;">
        API: localhost:8000<br>
        LLM: round-robin router<br>
        METRICS: psutil (live)
        </div>
        """, unsafe_allow_html=True)


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="phoenix-header">
    <div class="phoenix-title">🔥 PHOENIX</div>
    <div class="phoenix-sub">Self-Healing Infrastructure AI · Real Metrics · Human-in-the-Loop</div>
</div>
""", unsafe_allow_html=True)


# ── Handle forced anomaly injection ──────────────────────────────────────────
if force_anomaly_btn:
    with st.spinner("🚨 Injecting anomaly and running pipeline..."):
        report = fetch_report_ondemand(force_anomaly=True)
else:
    report = fetch_latest()

# Waiting for first check
if report is None or report.get("status") == "no_data":
    st.markdown("""
    <div style="text-align: center; padding: 60px 20px;">
        <div style="font-family: 'Orbitron', monospace; font-size: 1.2rem; color: #ff9a4a;
                    letter-spacing: 3px; margin-bottom: 16px;">
            🔄 INITIALIZING MONITORING
        </div>
        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; color: #6a85c0;">
            The background agent pipeline is running its first check...<br>
            Dashboard will auto-update in a few seconds.
        </div>
    </div>
    """, unsafe_allow_html=True)
    time.sleep(3)
    st.rerun()


# ── HITL: Pending Approvals Section ──────────────────────────────────────────
pending_data = fetch_pending()
if pending_data and pending_data.get("count", 0) > 0:
    st.markdown('<div class="section-header">🔐 Pending Approvals — Human-in-the-Loop</div>', unsafe_allow_html=True)

    for incident in pending_data["pending_incidents"]:
        inc_id = incident["incident_id"]
        inc_sev = incident["severity"]
        inc_type = incident.get("anomaly_type", "Unknown")
        inc_action = incident.get("proposed_action", "N/A")
        inc_diagnosis = incident.get("diagnosis_summary", "N/A")
        sev_c = "#ff6b7a" if inc_sev == "CRITICAL" else "#f4a261"

        st.markdown(f"""
        <div class="pending-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                <div>
                    <span class="status-badge badge-awaiting">⏳ AWAITING APPROVAL</span>
                    &nbsp;
                    <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: #6a85c0;">
                        {inc_id}
                    </span>
                </div>
                <span class="status-badge {'badge-critical' if inc_sev == 'CRITICAL' else 'badge-high'}">{inc_sev}</span>
            </div>
            <div style="font-size: 0.9rem; font-weight: 600; color: #e0e6f0; margin-bottom: 6px;">
                {inc_type}
            </div>
            <div style="font-size: 0.8rem; color: #a0b0cc; margin-bottom: 8px;">
                <b style="color: #ff9a4a;">Root Cause:</b> {inc_diagnosis}<br>
                <b style="color: #ff9a4a;">Proposed Fix:</b> {inc_action}
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button(f"✅ APPROVE FIX — {inc_id}", key=f"approve_{inc_id}", use_container_width=True):
            with st.spinner(f"🔧 Executing approved healing for {inc_id}..."):
                result = approve_incident(inc_id)
                if result and result.get("status") == "approved":
                    healing = result.get("healing", {})
                    if healing.get("recovery_success"):
                        st.success(f"✅ Incident {inc_id} healed successfully! {healing.get('message', '')}")
                    else:
                        st.warning(f"⚠️ Partial recovery for {inc_id}. {healing.get('message', '')}")
                    time.sleep(2)
                    st.rerun()
                elif result:
                    st.error(f"❌ {result.get('message', 'Approval failed.')}")


# ── Monitoring stats bar ─────────────────────────────────────────────────────
if status:
    stat_cols = st.columns(5)
    stats = [
        ("Total Checks", status.get("total_checks", 0), "#ff9a4a"),
        ("Anomalies Found", status.get("total_anomalies", 0), "#ff6b7a"),
        ("Auto-Healed", status.get("total_healed", 0), "#4cc99b"),
        ("Pending Approval", status.get("pending_approvals", 0), "#ffcc55"),
        ("Last Check", status.get("last_check_at", "—"), "#6a85c0"),
    ]
    for col, (label, value, color) in zip(stat_cols, stats):
        with col:
            display = value if isinstance(value, str) else str(value)
            if isinstance(value, str) and len(value) > 10:
                display = value.split(" ")[1] if " " in value else value
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-value" style="color: {color}; font-size: {'0.9rem' if isinstance(value, str) else '1.5rem'};">{display}</div>
                <div class="stat-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)


# ── Unpack data ───────────────────────────────────────────────────────────────
metrics = report.get("metrics", {})
monitoring = report.get("monitoring_report", {})
diagnosis = report.get("diagnosis") or {}
solutions_report = report.get("solutions") or {}
decision = report.get("decision") or {}
healing = report.get("healing") or {}
timeline = report.get("timeline") or {}

is_anomaly = report.get("anomaly_detected", False)
severity = monitoring.get("overall_severity", "NONE")
violations = monitoring.get("violations", [])
data_source = metrics.get("source", "live")

THRESHOLDS = {
    "cpu_usage": 85.0,
    "memory_usage": 88.0,
    "api_latency_ms": 1500.0,
    "disk_io_mbps": 450.0,
    "network_errors": 20,
}


# ── Status banner ─────────────────────────────────────────────────────────────
healing_status = healing.get("status", "")

if is_anomaly:
    badge_cls = severity_class(severity)

    if healing_status == "AWAITING_APPROVAL":
        heal_cls = "badge-awaiting"
        heal_display = "⏳ AWAITING APPROVAL"
    elif healing.get("recovery_success"):
        heal_cls = "badge-recovered"
        heal_display = healing_status
    else:
        heal_cls = badge_cls
        heal_display = healing_status or "IN PROGRESS"

    st.markdown(f"""
    <div style="background: rgba(230,57,70,0.08); border: 1px solid #e63946; 
                border-radius: 10px; padding: 14px 20px; margin-bottom: 20px; 
                display: flex; justify-content: space-between; align-items: center;">
        <div>
            <span class="status-badge {badge_cls}">{severity} INCIDENT</span>
            &nbsp;&nbsp;
            <span style="font-size: 0.9rem; font-weight: 600; color: #e0e6f0;">
                {monitoring.get('anomaly_type') or 'Anomaly Detected'} — {len(violations)} violation(s)
            </span>
        </div>
        <span class="status-badge {heal_cls}">{heal_display}</span>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="background: rgba(42,157,143,0.08); border: 1px solid #2a9d8f; 
                border-radius: 10px; padding: 14px 20px; margin-bottom: 20px;">
        <span class="status-badge badge-normal">✅ SYSTEM HEALTHY</span>
        &nbsp;&nbsp;
        <span style="font-size: 0.9rem; color: #c5d0e8;">All metrics within normal thresholds.</span>
    </div>
    """, unsafe_allow_html=True)


# ── Metrics row ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📊 Infrastructure Metrics (Live via psutil)</div>', unsafe_allow_html=True)

cols = st.columns(5)
metric_defs = [
    ("cpu_usage", "CPU Usage", "%", 85),
    ("memory_usage", "Memory", "%", 88),
    ("api_latency_ms", "API Latency", "ms", 1500),
    ("disk_io_mbps", "Disk I/O", "MB/s", 450),
    ("network_errors", "Net Errors", "", 20),
]

source_cls = "source-injected" if data_source == "injected" else "source-live"
source_label = "INJECTED" if data_source == "injected" else "LIVE"

for col, (key, label, unit, threshold) in zip(cols, metric_defs):
    val = metrics.get(key, 0)
    css_class = metric_card_class(val, threshold)
    color = metric_color(val, threshold)
    display = f"{val:.0f}{unit}" if unit else str(int(val))
    with col:
        st.markdown(f"""
        <div class="metric-card {css_class}">
            <div class="metric-label">{label}</div>
            <div class="metric-value" style="color: {color};">{display}</div>
            <div style="font-size: 0.65rem; color: #4a6aaa; font-family: 'JetBrains Mono', monospace;">
                thresh: {threshold}{unit}
            </div>
            <div class="metric-source {source_cls}">{source_label}</div>
        </div>
        """, unsafe_allow_html=True)


# ── Two-column layout: Agents left, Timeline right ───────────────────────────
st.markdown('<div class="section-header">🤖 Agent Pipeline Results</div>', unsafe_allow_html=True)

left, right = st.columns([3, 2], gap="large")

with left:
    # Monitoring report
    st.markdown("""<div class="agent-card">
        <div class="agent-title">🔍 Monitoring Agent</div>""", unsafe_allow_html=True)
    if violations:
        for v in violations:
            sev_c = {"CRITICAL": "#ff6b7a","HIGH":"#f4a261","MEDIUM":"#ffcc55","LOW":"#4cc99b"}.get(v["severity"], "#fff")
            st.markdown(f"""
            <div style="display: flex; justify-content: space-between; 
                        padding: 6px 10px; background: rgba(255,255,255,0.03); 
                        border-radius: 6px; margin-bottom: 6px;">
                <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.82rem;">
                    {v['metric']}
                </span>
                <span style="color: {sev_c}; font-family: 'JetBrains Mono', monospace; font-size: 0.82rem;">
                    {v['value']} / {v['threshold']} (+{v['excess_pct']}%) — {v['severity']}
                </span>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown('<div class="agent-content" style="color: #4cc99b;">✅ No violations detected.</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    if diagnosis:
        st.markdown(f"""<div class="agent-card">
            <div class="agent-title">🧠 Diagnosis Agent</div>
            <div class="agent-content">
                <b style="color:#ff9a4a;">Root Cause:</b> {diagnosis.get('root_cause', 'N/A')}<br><br>
                <b style="color:#ff9a4a;">Impact:</b> {diagnosis.get('impact_summary', 'N/A')}<br><br>
                <b style="color:#ff9a4a;">Technical Detail:</b> {diagnosis.get('technical_detail', 'N/A')}<br><br>
                <span style="font-size: 0.78rem; color: #6a85c0;">
                    Confidence: {diagnosis.get('confidence', 'N/A')} | 
                    Affected: {', '.join(diagnosis.get('affected_components', []))}
                </span>
            </div>
        </div>""", unsafe_allow_html=True)

    if solutions_report:
        st.markdown('<div class="agent-card"><div class="agent-title">💡 Solution Agent</div>', unsafe_allow_html=True)
        selected_id = decision.get("selected_solution", {}).get("id")
        for sol in solutions_report.get("solutions", []):
            is_sel = sol.get("id") == selected_id
            card_cls = "solution-card selected" if is_sel else "solution-card"
            risk_colors = {"LOW":"#4cc99b","MEDIUM":"#ffcc55","HIGH":"#f4a261"}
            risk_c = risk_colors.get(sol.get("risk_level",""), "#fff")
            sel_tag = " 🏆 SELECTED" if is_sel else ""
            st.markdown(f"""
            <div class="{card_cls}">
                <div class="sol-rank">OPTION {sol.get('id')}{sel_tag}</div>
                <div class="sol-title">{sol.get('action', 'N/A')}</div>
                <div style="font-size: 0.8rem; color: #a0b0cc; margin: 6px 0 8px;">
                    {sol.get('description', '')}
                </div>
                <div class="sol-meta">
                    ETA: {sol.get('estimated_recovery_time_minutes')} min &nbsp;|&nbsp;
                    Risk: <span style="color:{risk_c}">{sol.get('risk_level')}</span> &nbsp;|&nbsp;
                    Score: {sol.get('effectiveness_score')}
                </div>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    if decision and decision.get("selected_solution"):
        sel = decision["selected_solution"]
        st.markdown(f"""<div class="agent-card">
            <div class="agent-title">⚖️ Decision Agent</div>
            <div class="agent-content">
                <b style="color:#ff9a4a;">Selected:</b> {sel.get('action')}<br>
                <span style="font-size: 0.8rem; color: #6a85c0; font-family: 'JetBrains Mono', monospace;">
                    Decision Score: {sel.get('decision_score', 'N/A')}
                </span><br><br>
                <span style="font-size: 0.82rem; color: #a0b0cc;">{decision.get('decision_rationale','')}</span>
            </div>
        </div>""", unsafe_allow_html=True)

    if healing:
        if healing_status == "AWAITING_APPROVAL":
            status_color = "#ffcc55"
        elif healing.get("recovery_success"):
            status_color = "#4cc99b"
        else:
            status_color = "#f4a261"

        st.markdown(f"""<div class="agent-card" style="border-color: {status_color}30;">
            <div class="agent-title">🔧 Healing Agent</div>
            <div class="agent-content">
                <span style="color: {status_color}; font-weight: 600; font-size: 0.95rem;">
                    {healing.get('message', '')}
                </span><br><br>
            """, unsafe_allow_html=True)

        # Show real action result if present
        real_action = healing.get("real_action_result", {})
        if real_action and real_action.get("action"):
            ra_success = real_action.get("success", False)
            ra_color = "#4cc99b" if ra_success else "#f4a261"
            st.markdown(f"""
            <div style="background: rgba(255,255,255,0.03); border: 1px solid {ra_color}33;
                        border-radius: 8px; padding: 12px 16px; margin-bottom: 12px;">
                <div style="font-family: 'Orbitron', monospace; font-size: 0.65rem; 
                            letter-spacing: 2px; color: {ra_color}; margin-bottom: 6px;">
                    ⚡ REAL ACTION EXECUTED
                </div>
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; color: #c5d0e8;">
                    Action: <b>{real_action.get('action', 'N/A')}</b><br>
                    Status: <span style="color: {ra_color};">{'✅ Success' if ra_success else '❌ Failed'}</span><br>
                    Details: {real_action.get('details', 'N/A')}
                </div>
            </div>
            """, unsafe_allow_html=True)

        # Post recovery metrics
        post = healing.get("post_recovery_metrics", {})
        if post:
            st.markdown('<b style="color:#ff9a4a; font-size:0.8rem;">Post-Recovery Metrics:</b>', unsafe_allow_html=True)
            pcols = st.columns(3)
            pm_defs = [("cpu_usage","%"),("memory_usage","%"),("api_latency_ms","ms")]
            for pcol, (pk, punit) in zip(pcols, pm_defs):
                pv = post.get(pk, 0)
                with pcol:
                    st.markdown(f"""
                    <div style="text-align:center; padding: 8px; background: rgba(255,255,255,0.03); 
                                border-radius: 8px; border: 1px solid #1e2d4a;">
                        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.6rem; 
                                    color: #6a85c0; letter-spacing: 1.5px;">{pk.replace('_',' ').upper()}</div>
                        <div style="font-family: 'Orbitron', monospace; font-size: 1.1rem; 
                                    color: #4cc99b;">{pv:.0f}{punit}</div>
                    </div>""", unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)


with right:
    st.markdown('<div style="margin-bottom: 8px;"><div class="agent-title" style="font-family: \'Orbitron\', monospace; font-size: 0.75rem; letter-spacing: 3px; color: #ff9a4a;">🌅 Incident Timeline</div>', unsafe_allow_html=True)

    if timeline.get("incident_id"):
        st.markdown(f"""
        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; 
                    color: #6a85c0; margin-bottom: 16px;">
            {timeline.get('incident_id')} · {timeline.get('resolution_status','')}
        </div>
        """, unsafe_allow_html=True)

    for event in timeline.get("events", []):
        phase = event.get("phase","")
        phase_colors = {
            "DETECTION": "#4a6aff",
            "DIAGNOSIS": "#9a4aff",
            "REMEDIATION": "#ff9a4a",
            "HEALING": "#ff4a6a",
            "RESOLUTION": "#4cc99b",
        }
        phase_c = phase_colors.get(phase, "#6a85c0")

        st.markdown(f"""
        <div class="timeline-event">
            <div class="timeline-icon">{event.get('icon','●')}</div>
            <div class="timeline-ts">{event.get('timestamp','')}</div>
            <div class="timeline-body">
                <div style="margin-bottom: 3px;">
                    <span style="font-size: 0.6rem; font-family: 'JetBrains Mono', monospace; 
                                 letter-spacing: 1.5px; padding: 1px 6px; border-radius: 3px; 
                                 background: {phase_c}22; color: {phase_c}; border: 1px solid {phase_c}44;">
                        {phase}
                    </span>
                    <span style="font-size: 0.72rem; color: #7a90b8; margin-left: 6px; 
                                 font-family: 'JetBrains Mono', monospace;">
                        {event.get('agent','')}
                    </span>
                </div>
                <div class="timeline-event-title">{event.get('event','')}</div>
                <div class="timeline-detail">{event.get('detail','')[:120]}{'…' if len(event.get('detail','')) > 120 else ''}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    if timeline.get("summary"):
        st.markdown(f"""
        <div style="margin-top: 16px; padding: 12px 16px; background: rgba(76,201,155,0.06); 
                    border: 1px solid #2a9d8f33; border-radius: 8px; 
                    font-size: 0.8rem; color: #a0b8a0; font-style: italic; line-height: 1.6;">
            {timeline.get('summary','')}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    # ── Incident History ──────────────────────────────────────────────────────
    history_data = fetch_history(limit=5)
    if history_data and history_data.get("incidents"):
        st.markdown('<div class="section-header" style="margin-top: 32px;">📋 Recent Incidents</div>', unsafe_allow_html=True)
        for inc in history_data["incidents"]:
            inc_mon = inc.get("monitoring_report", {})
            inc_heal = inc.get("healing", {})
            inc_type = inc_mon.get("anomaly_type", "Unknown")
            inc_sev = inc_mon.get("overall_severity", "NONE")
            inc_time = inc.get("checked_at", "")
            
            heal_status = inc_heal.get("status", "")
            if heal_status == "AWAITING_APPROVAL":
                inc_status = "⏳ Pending"
            elif inc_heal.get("recovery_success"):
                inc_status = "✅ Healed"
            else:
                inc_status = "⚠️ Partial"
            
            approved = " · 👤 Human Approved" if inc.get("approved_by_human") else ""
            sev_c = {"CRITICAL":"#ff6b7a","HIGH":"#f4a261","MEDIUM":"#ffcc55"}.get(inc_sev, "#4cc99b")

            st.markdown(f"""
            <div class="history-card">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-size: 0.82rem; font-weight: 600; color: #e0e6f0;">{inc_type}</span>
                    <span style="font-size: 0.7rem; color: {sev_c}; font-family: 'JetBrains Mono', monospace;">{inc_sev}</span>
                </div>
                <div style="font-size: 0.72rem; color: #6a85c0; font-family: 'JetBrains Mono', monospace; margin-top: 4px;">
                    {inc_time} · {inc_status}{approved}
                </div>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# V2 OBSERVABILITY PANELS
# ══════════════════════════════════════════════════════════════════════════════

# ── Log Intelligence Panel ────────────────────────────────────────────────────
st.markdown('<div class="section-header">📋 Log Intelligence (Distributed Services)</div>', unsafe_allow_html=True)

try:
    logs_resp = fetch_logs(20)
    errors_resp = fetch_log_errors()

    log_left, log_right = st.columns([3, 2], gap="large")

    with log_left:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">LIVE LOG STREAM</div>""", unsafe_allow_html=True)

        logs = logs_resp.get("logs", [])
        if logs:
            for log in logs[-15:]:  # Show last 15
                lvl = log.get("level", "INFO")
                svc = log.get("service", "unknown")
                msg = log.get("message", "")
                lvl_colors = {
                    "INFO": "#4cc99b",
                    "WARN": "#ffcc55",
                    "ERROR": "#ff6b7a",
                    "FATAL": "#ff3355",
                }
                lvl_c = lvl_colors.get(lvl, "#6a85c0")
                st.markdown(f"""
                <div style="display: flex; gap: 8px; padding: 3px 0; 
                            border-bottom: 1px solid #1a2540; font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;">
                    <span style="color: {lvl_c}; min-width: 42px; font-weight: 700;">{lvl}</span>
                    <span style="color: #6a85c0; min-width: 90px;">[{svc}]</span>
                    <span style="color: #c5d0e8;">{msg[:80]}{'...' if len(msg) > 80 else ''}</span>
                </div>""", unsafe_allow_html=True)
        else:
            st.markdown('<div class="agent-content" style="color: #4cc99b;">No logs yet. Monitoring will generate logs automatically.</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with log_right:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">ERROR CLUSTERING</div>""", unsafe_allow_html=True)

        total_errors = errors_resp.get("total_errors", 0)
        services_affected = errors_resp.get("services_affected", [])
        clusters = errors_resp.get("clusters", {})

        if total_errors > 0:
            st.markdown(f"""
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; margin-bottom: 12px;">
                <span style="color: #ff6b7a; font-size: 1.3rem; font-family: 'Orbitron', monospace;">{total_errors}</span>
                <span style="color: #6a85c0;"> errors across </span>
                <span style="color: #f4a261;">{len(services_affected)}</span>
                <span style="color: #6a85c0;"> services</span>
            </div>""", unsafe_allow_html=True)

            for svc, data in clusters.items():
                st.markdown(f"""
                <div style="padding: 6px 10px; background: rgba(255,255,255,0.03); 
                            border-radius: 6px; margin-bottom: 6px;">
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; 
                                color: #ff9a4a; font-weight: 700;">{svc.upper()} ({data['total_errors']} errors)</div>""", unsafe_allow_html=True)
                for e in data.get("top_errors", [])[:2]:
                    st.markdown(f"""
                    <div style="font-size: 0.68rem; color: #a0b0cc; font-family: 'JetBrains Mono', monospace; 
                                padding-left: 8px;">
                        [{e['count']}x] {e['message'][:65]}{'...' if len(e['message']) > 65 else ''}
                    </div>""", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown('<div class="agent-content" style="color: #4cc99b;">No errors in recent logs.</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

except Exception:
    st.markdown('<div class="agent-content" style="color: #6a85c0;">Log data loading...</div>', unsafe_allow_html=True)


# ── Distributed Trace Analysis Panel ─────────────────────────────────────────
st.markdown('<div class="section-header">🔗 Distributed Trace Analysis</div>', unsafe_allow_html=True)

try:
    traces_resp = fetch_traces(10)
    analysis = traces_resp.get("analysis", {})
    traces = traces_resp.get("traces", [])

    trace_left, trace_right = st.columns([2, 3], gap="large")

    with trace_left:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">TRACE STATISTICS</div>""", unsafe_allow_html=True)

        total_traces = analysis.get("total_traces", 0)
        if total_traces > 0:
            avg_lat = analysis.get("avg_latency_ms", 0)
            p95 = analysis.get("p95_latency_ms", 0)
            p99 = analysis.get("p99_latency_ms", 0)
            err_rate = analysis.get("error_rate", 0)
            anom_count = analysis.get("anomalous_traces", 0)

            avg_c = "#4cc99b" if avg_lat < 300 else "#ffcc55" if avg_lat < 800 else "#ff6b7a"
            err_c = "#4cc99b" if err_rate < 5 else "#ffcc55" if err_rate < 15 else "#ff6b7a"

            st.markdown(f"""
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
                <div class="stat-card">
                    <div class="stat-value" style="color: {avg_c}; font-size: 1.2rem;">{avg_lat:.0f}ms</div>
                    <div class="stat-label">Avg Latency</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" style="color: #f4a261; font-size: 1.2rem;">{p95:.0f}ms</div>
                    <div class="stat-label">P95 Latency</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" style="color: #ff6b7a; font-size: 1.2rem;">{p99:.0f}ms</div>
                    <div class="stat-label">P99 Latency</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" style="color: {err_c}; font-size: 1.2rem;">{err_rate}%</div>
                    <div class="stat-label">Error Rate</div>
                </div>
            </div>
            <div style="text-align: center; margin-top: 8px; font-family: 'JetBrains Mono', monospace;
                        font-size: 0.7rem; color: #6a85c0;">
                {total_traces} traces | {anom_count} anomalous
            </div>""", unsafe_allow_html=True)

            # Show bottleneck services
            bottlenecks = analysis.get("bottleneck_services", [])
            if bottlenecks:
                st.markdown("""<div style="margin-top: 12px; font-family: 'Orbitron', monospace; 
                            font-size: 0.6rem; letter-spacing: 2px; color: #ff9a4a;">TOP BOTTLENECKS</div>""", unsafe_allow_html=True)
                for bn in bottlenecks:
                    st.markdown(f"""
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #f4a261; padding: 2px 0;">
                        {bn['service']}: {bn['count']} events
                    </div>""", unsafe_allow_html=True)
        else:
            st.markdown('<div class="agent-content" style="color: #4cc99b;">No traces yet.</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with trace_right:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">TRACE WATERFALL (Recent)</div>""", unsafe_allow_html=True)

        if traces:
            for t in traces[-5:]:  # Show last 5 traces
                tid = t.get("trace_id", "")[-10:]
                total_ms = t.get("total_duration_ms", 0)
                has_err = t.get("has_error", False)
                is_anom = t.get("is_anomalous", False)
                endpoint = t.get("endpoint", "")

                border_c = "#ff6b7a" if has_err else "#ffcc55" if is_anom else "#1e2d4a"
                st.markdown(f"""
                <div style="padding: 8px 12px; border: 1px solid {border_c}; border-radius: 8px; 
                            margin-bottom: 6px; background: rgba(255,255,255,0.02);">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                        <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: #6a85c0;">
                            ...{tid} | {endpoint}
                        </span>
                        <span style="font-family: 'Orbitron', monospace; font-size: 0.72rem; 
                                    color: {'#ff6b7a' if total_ms > 500 else '#4cc99b'};">
                            {total_ms:.0f}ms
                        </span>
                    </div>
                    <div style="display: flex; gap: 2px; height: 6px;">""", unsafe_allow_html=True)

                # Render span bars
                spans = t.get("spans", [])
                total = max(total_ms, 1)
                for span in spans:
                    span_ms = span.get("duration_ms", 0)
                    span_pct = max(2, (span_ms / total) * 100)
                    span_status = span.get("status", "ok")
                    span_c = {"ok": "#2a9d8f", "slow": "#f4a261", "error": "#e63946", "timeout": "#ff3355"}.get(span_status, "#2a9d8f")
                    st.markdown(f"""
                        <div style="width: {span_pct}%; background: {span_c}; border-radius: 2px; height: 100%;" 
                             title="{span.get('service_name','')}: {span_ms:.0f}ms ({span_status})"></div>""", unsafe_allow_html=True)

                st.markdown("""</div></div>""", unsafe_allow_html=True)

                # Show bottleneck if present
                bn = t.get("bottleneck")
                if bn:
                    st.markdown(f"""
                    <div style="font-size: 0.62rem; color: #f4a261; font-family: 'JetBrains Mono', monospace; 
                                margin-top: -4px; margin-bottom: 4px; padding-left: 12px;">
                        Bottleneck: {bn['service']} ({bn['duration_ms']:.0f}ms, {bn['status']})
                    </div>""", unsafe_allow_html=True)
        else:
            st.markdown('<div class="agent-content" style="color: #4cc99b;">No traces yet.</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

except Exception:
    st.markdown('<div class="agent-content" style="color: #6a85c0;">Trace data loading...</div>', unsafe_allow_html=True)


# ── Dependency Graph Panel ────────────────────────────────────────────────────
st.markdown('<div class="section-header">🕸 Dependency Graph (Root Cause Engine)</div>', unsafe_allow_html=True)

try:
    graph_resp = fetch_graph()
    graph_nodes = graph_resp.get("nodes", [])

    g_left, g_right = st.columns([3, 2], gap="large")

    with g_left:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">SERVICE DEPENDENCY MAP</div>""", unsafe_allow_html=True)

        # Summary stats
        h_count = graph_resp.get("healthy_nodes", 0)
        d_count = graph_resp.get("degraded_nodes", 0)
        c_count = graph_resp.get("critical_nodes", 0)
        total_n = graph_resp.get("total_nodes", 0)

        st.markdown(f"""
        <div style="display: flex; gap: 16px; margin-bottom: 12px; font-family: 'JetBrains Mono', monospace; font-size: 0.75rem;">
            <span style="color: #4cc99b;">● {h_count} Healthy</span>
            <span style="color: #f4a261;">● {d_count} Degraded</span>
            <span style="color: #ff6b7a;">● {c_count} Critical</span>
            <span style="color: #6a85c0;">({total_n} total)</span>
        </div>""", unsafe_allow_html=True)

        # Render nodes as a grid
        node_cols = st.columns(3)
        for i, node in enumerate(graph_nodes):
            n_status = node.get("status", "healthy")
            n_name = node.get("name", node.get("id", ""))
            n_type = node.get("type", "")
            n_lat = node.get("latency_ms", 0)
            n_err = node.get("error_rate", 0)

            status_colors = {
                "healthy": ("#2a9d8f", "#0a1a1a"),
                "degraded": ("#f4a261", "#1a1a0a"),
                "critical": ("#ff6b7a", "#1a0a0a"),
                "down": ("#ff3355", "#1a0505"),
            }
            border_c, bg_c = status_colors.get(n_status, ("#2a9d8f", "#0a1a1a"))
            type_icons = {
                "gateway": "🌐", "web_server": "🖥", "application": "⚙",
                "microservice": "🔧", "database": "🗄", "cache": "💾",
                "queue": "📨", "broker": "📡",
            }
            icon = type_icons.get(n_type, "●")

            with node_cols[i % 3]:
                st.markdown(f"""
                <div style="background: {bg_c}; border: 1px solid {border_c}; border-radius: 8px;
                            padding: 10px 12px; margin-bottom: 8px; text-align: center;">
                    <div style="font-size: 1.1rem;">{icon}</div>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; 
                                color: {border_c}; font-weight: 700; margin-top: 2px;">
                        {n_name[:20]}
                    </div>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.55rem; color: #6a85c0; margin-top: 2px;">
                        {n_status.upper()} {'| ' + str(n_lat) + 'ms' if n_lat > 0 else ''}
                    </div>
                </div>""", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    with g_right:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">GRAPH ROOT CAUSE ANALYSIS</div>""", unsafe_allow_html=True)

        # Find critical/down nodes and run root cause analysis
        critical_nodes = [n for n in graph_nodes if n.get("status") in ("critical", "down")]
        if critical_nodes:
            node_id = critical_nodes[0].get("id", "")
            try:
                rca_resp = fetch_graph_rca(node_id)
                root_name = rca_resp.get("root_cause_name", "Unknown")
                path = rca_resp.get("traversal_path", [])
                confidence = rca_resp.get("confidence", "LOW")

                conf_c = {"HIGH": "#4cc99b", "MEDIUM": "#ffcc55", "LOW": "#f4a261"}.get(confidence, "#6a85c0")

                st.markdown(f"""
                <div style="margin-bottom: 12px;">
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: #6a85c0;">ROOT CAUSE:</div>
                    <div style="font-family: 'Orbitron', monospace; font-size: 1rem; color: #ff6b7a; margin: 4px 0;">
                        {root_name}
                    </div>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.68rem;">
                        <span style="color: #6a85c0;">Confidence:</span> 
                        <span style="color: {conf_c};">{confidence}</span>
                    </div>
                </div>""", unsafe_allow_html=True)

                # Show traversal path
                if path:
                    st.markdown("""<div style="font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; 
                                color: #6a85c0; margin-bottom: 6px;">TRAVERSAL PATH (BFS/DFS):</div>""", unsafe_allow_html=True)
                    for j, step in enumerate(path):
                        s_status = step.get("status", "healthy")
                        s_name = step.get("name", "")
                        s_c = {"healthy": "#4cc99b", "degraded": "#f4a261", "critical": "#ff6b7a", "down": "#ff3355"}.get(s_status, "#6a85c0")
                        arrow = "→ " if j > 0 else ""
                        st.markdown(f"""
                        <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; 
                                    color: {s_c}; padding: 2px 0 2px {j * 12}px;">
                            {arrow}{s_name} [{s_status.upper()}]
                        </div>""", unsafe_allow_html=True)
            except Exception:
                st.markdown('<div class="agent-content" style="color: #6a85c0;">RCA query failed.</div>', unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="text-align: center; padding: 20px;">
                <div style="font-size: 1.5rem;">✅</div>
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; color: #4cc99b; margin-top: 8px;">
                    All services healthy
                </div>
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: #6a85c0; margin-top: 4px;">
                    Graph traversal will activate<br>when anomalies are detected
                </div>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

except Exception:
    st.markdown('<div class="agent-content" style="color: #6a85c0;">Graph data loading...</div>', unsafe_allow_html=True)


# ── Chaos Engineering Panel ──────────────────────────────────────────────────
st.markdown('<div class="section-header">🐒 Chaos Engineering (Netflix Chaos Monkey)</div>', unsafe_allow_html=True)

try:
    chaos_resp = fetch_chaos_types()
    chaos_types = chaos_resp.get("chaos_types", [])

    chaos_left, chaos_right = st.columns([3, 2], gap="large")

    with chaos_left:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">AVAILABLE CHAOS EXPERIMENTS</div>""", unsafe_allow_html=True)

        for ct in chaos_types:
            sev = ct.get("severity", "MEDIUM")
            sev_c = {"HIGH": "#f4a261", "CRITICAL": "#ff6b7a", "MEDIUM": "#ffcc55"}.get(sev, "#6a85c0")

            st.markdown(f"""
            <div style="display: flex; justify-content: space-between; align-items: center;
                        padding: 8px 12px; background: rgba(255,255,255,0.03); 
                        border-radius: 8px; margin-bottom: 6px; border: 1px solid #1e2d4a;">
                <div>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; 
                                color: #e0e6f0; font-weight: 600;">{ct['name']}</div>
                    <div style="font-size: 0.68rem; color: #6a85c0; margin-top: 2px;">
                        {ct['description'][:60]}
                    </div>
                    <div style="font-size: 0.6rem; color: #4a6aaa; margin-top: 2px; font-style: italic;">
                        Netflix: {ct.get('netflix_equivalent', 'N/A')}
                    </div>
                </div>
                <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; 
                            color: {sev_c}; letter-spacing: 1px;">{sev}</span>
            </div>""", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # Chaos launch buttons
        ch_cols = st.columns(len(chaos_types))
        for ch_col, ct in zip(ch_cols, chaos_types):
            with ch_col:
                if st.button(f"🧨 {ct['name'][:10]}", key=f"chaos_{ct['id']}", use_container_width=True):
                    with st.spinner(f"Running chaos: {ct['name']}..."):
                        try:
                            result = requests.get(f"{API_BASE}/chaos/run/{ct['id']}?duration=10", timeout=60).json()
                            if result.get("status") == "COMPLETED":
                                st.success(f"Chaos '{ct['name']}' completed! PHOENIX should detect it shortly.")
                            else:
                                st.warning(f"Chaos result: {result.get('status', 'Unknown')}")
                        except Exception as e:
                            st.error(f"Chaos failed: {e}")

    with chaos_right:
        st.markdown("""<div class="agent-card">
            <div class="agent-title">EXPERIMENT HISTORY</div>""", unsafe_allow_html=True)

        try:
            hist_resp = fetch_chaos_history()
            experiments = hist_resp.get("experiments", [])

            if experiments:
                for exp in experiments[-5:]:
                    exp_name = exp.get("name", "Unknown")
                    exp_status = exp.get("status", "Unknown")
                    exp_sev = exp.get("severity", "MEDIUM")
                    elapsed = exp.get("elapsed_seconds", 0)

                    status_c = "#4cc99b" if exp_status == "COMPLETED" else "#ff6b7a"

                    st.markdown(f"""
                    <div style="padding: 8px 10px; border-bottom: 1px solid #1a2540;">
                        <div style="display: flex; justify-content: space-between;">
                            <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: #e0e6f0;">
                                {exp_name}
                            </span>
                            <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.65rem; color: {status_c};">
                                {exp_status}
                            </span>
                        </div>
                        <div style="font-size: 0.62rem; color: #6a85c0; font-family: 'JetBrains Mono', monospace;">
                            {exp_sev} | {elapsed:.1f}s elapsed
                        </div>
                    </div>""", unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="text-align: center; padding: 20px;">
                    <div style="font-size: 1.3rem;">🐒</div>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; 
                                color: #6a85c0; margin-top: 8px;">
                        No chaos experiments yet
                    </div>
                    <div style="font-size: 0.65rem; color: #4a6aaa; margin-top: 4px;">
                        Click a button to break the system!
                    </div>
                </div>""", unsafe_allow_html=True)
        except Exception:
            st.markdown('<div class="agent-content" style="color: #6a85c0;">History loading...</div>', unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

except Exception:
    st.markdown('<div class="agent-content" style="color: #6a85c0;">Chaos engine loading...</div>', unsafe_allow_html=True)


# ── Raw JSON expander ─────────────────────────────────────────────────────────
with st.expander("🔬 Raw API Response (JSON)", expanded=False):
    st.code(json.dumps(report, indent=2, default=str), language="json")


# ── Footer ────────────────────────────────────────────────────────────────────
now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
st.markdown(f"""
<div class="footer-bar">
    PHOENIX v5.0 · METRICS + LOGS + TRACES · GRAPH ROOT CAUSE · CHAOS ENGINEERING · 11 LLM PROVIDERS · {now_str}
</div>
""", unsafe_allow_html=True)

# ── Auto-refresh ──────────────────────────────────────────────────────────────
time.sleep(refresh_seconds)
st.rerun()
