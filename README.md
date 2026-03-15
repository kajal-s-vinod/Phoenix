# 🔥 PHOENIX — Self-Healing Infrastructure AI

> **Agentic AI system that autonomously detects, diagnoses, and heals infrastructure incidents in real time — using real system metrics, real healing actions, and human-in-the-loop approval.**

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🖥️ **Real System Metrics** | Live CPU, memory, disk I/O, and network data via `psutil` — not simulated |
| 🔧 **Real Healing Actions** | Executes actual OS-level fixes (temp cleanup, DNS flush, memory trim) |
| 🔐 **Human-in-the-Loop** | HIGH/CRITICAL incidents pause for manual approval before healing |
| 📨 **Webhook Alerting** | Instant Discord/Slack notifications with rich AI analysis embeds |
| 🧠 **LLM-Powered Diagnosis** | Root cause analysis and recovery strategies via Groq LLM |
| 🔄 **Round-Robin LLM Router** | Avoids rate limits by rotating across Groq, Gemini, Together AI & Cerebras |
| 📊 **Live Dashboard** | Streamlit UI with real-time metrics, agent pipeline, and incident timeline |

---

## Architecture

```mermaid
graph TD
    A[📊 Real Metrics - psutil] --> B[🔍 Monitoring Agent]
    B --> C{Anomaly?}
    C -->|No| D[✅ System Healthy]
    C -->|Yes| E[🧠 Diagnosis Agent - LLM]
    E --> F[💡 Solution Agent - LLM]
    F --> G[⚖️ Decision Agent]
    G --> H{Severity?}
    H -->|LOW / MEDIUM| I[🔧 Healing Agent - Auto]
    H -->|HIGH / CRITICAL| J[🔐 HITL Gate]
    J -->|Human Approves| I
    I --> K[🌅 Timeline Builder]
    K --> L[📊 Streamlit Dashboard]
    
    G --> M[📨 Webhook Alert]
    M --> N[Discord / Slack]
```

```
Real Metrics (psutil)
      ↓
Monitoring Agent        ← threshold-based anomaly detection
      ↓
Diagnosis Agent         ← LLM root-cause analysis (Groq)
      ↓
Solution Agent          ← LLM recovery strategy generation
      ↓
Decision Agent          ← scoring-based action selection
      ↓
HITL Gate               ← pauses HIGH/CRITICAL for human approval
      ↓
Healing Agent           ← REAL fix execution + simulated metrics
      ↓
Timeline Builder        ← incident event log
      ↓
Streamlit Dashboard     ← live visual output
```

---

## Project Structure

```
phoenix/
├── agents/
│   ├── monitoring_agent.py     # Threshold anomaly detection
│   ├── diagnosis_agent.py      # LLM root-cause analysis
│   ├── solution_agent.py       # LLM recovery strategy generation
│   ├── decision_agent.py       # Best action selection
│   ├── healing_agent.py        # Real + simulated fix execution
│   └── timeline_builder.py     # Incident event timeline
├── api/
│   └── main.py                 # FastAPI backend with HITL endpoints
├── dashboard/
│   └── app.py                  # Streamlit dashboard with approval UI
├── utils/
│   ├── metrics_generator.py    # REAL metrics via psutil
│   ├── healing_actions.py      # Safe OS-level healing commands
│   ├── webhook_notifier.py     # Discord/Slack webhook integration
│   ├── llm_router.py           # Round-robin LLM scheduler
│   ├── offline_fallback.py     # Offline heuristic rule engine
│   ├── incident_memory.py      # RAG-lite incident learning loop
│   ├── anomaly_detector.py     # Z-score statistical anomaly detection
│   ├── predictive_engine.py    # Linear regression failure prediction
│   ├── process_inspector.py    # Process-level CPU/memory investigation
│   └── infra_map.py            # Simulated multi-node infrastructure topology
├── orchestrator.py             # Multi-agent pipeline coordinator + HITL
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup

### 1. Clone / extract the project

```bash
cd phoenix
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your API key and (optional) webhooks

```bash
cp .env.example .env
# Edit .env and paste your key:
# GROQ_API_KEY=gsk_...
#
# Optional — for Discord/Slack alerting:
# DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
# SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
```

Get your Groq API key at: https://console.groq.com

---

## Running the System

### Terminal 1 — Start the FastAPI backend

```bash
cd phoenix
uvicorn api.main:app --reload --port 8000
```

You should see: `Uvicorn running on http://127.0.0.1:8000`

### Terminal 2 — Start the Streamlit dashboard

```bash
cd phoenix
streamlit run dashboard/app.py
```

The dashboard opens at: http://localhost:8501

---

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | System status |
| `/health` | GET | Health check |
| `/monitor` | GET | Run full agent pipeline (random anomaly chance) |
| `/monitor?force_anomaly=true` | GET | Force an anomaly injection |
| `/monitor/anomaly` | GET | Always injects an anomaly (demo shortcut) |
| `/monitor/latest` | GET | Get latest monitoring report (no new run) |
| `/monitor/status` | GET | Monitoring stats and status |
| `/monitor/history?limit=10` | GET | Recent incident history |
| `/monitor/start?interval=15` | GET | Start background monitoring loop |
| `/monitor/stop` | GET | Stop background monitoring loop |
| `/monitor/pending` | GET | List incidents awaiting human approval |
| `/monitor/approve/{incident_id}` | POST | Approve a pending HIGH/CRITICAL incident |

---

## Human-in-the-Loop (HITL) Flow

1. An anomaly with **HIGH** or **CRITICAL** severity is detected
2. The pipeline runs through Diagnosis → Solution → Decision
3. Instead of auto-healing, the incident **pauses** and enters the approval queue
4. A **Discord/Slack alert** is sent with the AI's analysis and proposed fix
5. The operator reviews the incident on the dashboard and clicks **"✅ Approve Fix"**
6. The Healing Agent executes the approved recovery action
7. LOW/MEDIUM severity incidents are **auto-healed** without human intervention

---

## Real Healing Actions

| Anomaly Type | Action Executed | Description |
|---|---|---|
| CPU Spike | `flush_memory_working_set` | Trims process working set to free memory |
| Memory Leak | `clear_temp_cache` | Clears temp files from system temp directory |
| High API Latency | `flush_dns_cache` | Runs `ipconfig /flushdns` on Windows |
| Disk I/O Saturation | `clear_temp_cache` | Removes temp files to reduce disk pressure |
| Network Degradation | `flush_dns_cache` | Flushes DNS resolver cache |
| Cascading Failure | `clear_temp_cache` | Emergency temp cleanup |

---

## Dashboard Features

- **Live metrics** — REAL CPU, memory, API latency, disk I/O, network errors via `psutil`
- **Data source badges** — Shows whether metrics are `LIVE` or `INJECTED` (anomaly overlay)
- **HITL approval panel** — Pending HIGH/CRITICAL incidents with "Approve Fix" buttons
- **Incident banner** — Colour-coded severity (CRITICAL / HIGH / MEDIUM / LOW)
- **Agent pipeline cards** — Output from all 6 agents, updated per run
- **Real action results** — Shows what OS-level action was executed and its outcome
- **Solution comparison** — All 3 recovery options ranked, winner highlighted
- **Incident timeline** — Full event log with timestamps and phase labels
- **Webhook status** — Shows Discord/Slack integration status in sidebar
- **Auto-refresh** — Configurable polling (5s / 10s / 15s / 30s)
- **Force anomaly toggle** — Always shows the full pipeline for demos
- **Raw JSON viewer** — Inspect the complete API response

---

## Hackathon Demo Tips

1. Click **🚨 INJECT ANOMALY** in the sidebar — guarantees a full pipeline run
2. If severity is HIGH/CRITICAL, you'll see the **"⏳ Pending Approval"** card appear
3. Click **"✅ Approve Fix"** to demonstrate the HITL flow
4. Watch the **Real Action Executed** card show actual OS-level healing results
5. If Discord is configured, check your channel for the rich AI diagnosis notification
6. The metrics cards show `LIVE` badges — proving real system data, not simulation
7. Use the **Raw API Response** expander to show judges the structured data
8. The FastAPI docs are available at http://localhost:8000/docs

---

## Technology Stack

| Layer | Technology |
|---|---|
| AI Reasoning | Groq LLM (`llama-3.3-70b-versatile`) |
| Backend API | FastAPI + Uvicorn |
| Dashboard | Streamlit |
| System Metrics | `psutil` (real local monitoring) |
| Healing Actions | Python `subprocess` + `os` (real OS commands) |
| Webhook Alerting | Discord / Slack via HTTP webhooks |
| Agent Architecture | Modular multi-agent pipeline with HITL |
| Environment | Python 3.10+ |
