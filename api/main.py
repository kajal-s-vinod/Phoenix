"""
api/main.py
PHOENIX FastAPI Backend — exposes the agent pipeline via REST.
Includes background monitoring loop and HITL approval endpoints.
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import sys
import os
import threading
import time
from datetime import datetime

# Allow imports from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator import PhoenixOrchestrator

app = FastAPI(
    title="PHOENIX Self-Healing Infrastructure AI",
    description="Agentic AI system for automated infrastructure incident detection and recovery.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = PhoenixOrchestrator()

# ── In-memory state for continuous monitoring ─────────────────────────────────
monitor_state = {
    "is_running": False,
    "interval_seconds": 15,
    "latest_report": None,
    "history": [],           # list of past incident reports
    "total_checks": 0,
    "total_anomalies": 0,
    "total_healed": 0,
    "total_awaiting": 0,
    "started_at": None,
    "last_check_at": None,
}

MAX_HISTORY = 50  # keep last 50 incident reports


def _monitoring_loop():
    """Background thread that continuously runs the agent pipeline."""
    while monitor_state["is_running"]:
        try:
            report = orchestrator.run(force_anomaly=False)
            report["checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            monitor_state["latest_report"] = report
            monitor_state["total_checks"] += 1
            monitor_state["last_check_at"] = report["checked_at"]

            if report.get("anomaly_detected"):
                monitor_state["total_anomalies"] += 1

                healing = report.get("healing", {})
                if healing.get("recovery_success"):
                    monitor_state["total_healed"] += 1
                elif healing.get("status") == "AWAITING_APPROVAL":
                    monitor_state["total_awaiting"] += 1

                # Store in history
                monitor_state["history"].insert(0, report)
                if len(monitor_state["history"]) > MAX_HISTORY:
                    monitor_state["history"] = monitor_state["history"][:MAX_HISTORY]

        except Exception as e:
            print(f"[PHOENIX] Monitoring error: {e}")

        # Sleep in small increments so we can stop quickly
        for _ in range(monitor_state["interval_seconds"] * 2):
            if not monitor_state["is_running"]:
                break
            time.sleep(0.5)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "system": "PHOENIX",
        "version": "3.0.0",
        "status": "operational",
        "monitoring": "active" if monitor_state["is_running"] else "idle",
        "description": "Self-Healing Infrastructure AI — Real Metrics + HITL Approval",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
def auto_start_monitoring():
    """Automatically start the monitoring loop when the server boots."""
    monitor_state["is_running"] = True
    monitor_state["started_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    thread = threading.Thread(target=_monitoring_loop, daemon=True)
    thread.start()
    print("[PHOENIX] Continuous monitoring started automatically.")


@app.get("/monitor/start")
def start_monitoring(interval: int = Query(default=15, ge=5, le=120)):
    """Start the background monitoring loop."""
    if monitor_state["is_running"]:
        return {"status": "already_running", "interval": monitor_state["interval_seconds"]}

    monitor_state["is_running"] = True
    monitor_state["interval_seconds"] = interval
    monitor_state["started_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    thread = threading.Thread(target=_monitoring_loop, daemon=True)
    thread.start()

    return {"status": "started", "interval": interval}


@app.get("/monitor/stop")
def stop_monitoring():
    """Stop the background monitoring loop."""
    monitor_state["is_running"] = False
    return {"status": "stopped"}


@app.get("/monitor/status")
def monitoring_status():
    """Get the current monitoring status and stats."""
    return {
        "is_running": monitor_state["is_running"],
        "interval_seconds": monitor_state["interval_seconds"],
        "started_at": monitor_state["started_at"],
        "last_check_at": monitor_state["last_check_at"],
        "total_checks": monitor_state["total_checks"],
        "total_anomalies": monitor_state["total_anomalies"],
        "total_healed": monitor_state["total_healed"],
        "total_awaiting_approval": monitor_state["total_awaiting"],
        "pending_approvals": len(orchestrator.pending_approvals),
        "history_count": len(monitor_state["history"]),
    }


@app.get("/monitor/latest")
def latest_report():
    """Get the most recent monitoring report (does NOT trigger a new run)."""
    if monitor_state["latest_report"] is None:
        return {"status": "no_data", "message": "No monitoring data yet. Pipeline is warming up..."}
    return monitor_state["latest_report"]


@app.get("/monitor/history")
def incident_history(limit: int = Query(default=10, ge=1, le=50)):
    """Get recent incident history (only anomalies)."""
    return {
        "total_incidents": monitor_state["total_anomalies"],
        "total_healed": monitor_state["total_healed"],
        "incidents": monitor_state["history"][:limit],
    }


@app.get("/monitor")
def monitor(force_anomaly: bool = Query(default=False)):
    """Run the pipeline on-demand (one-shot). The background loop handles continuous monitoring."""
    report = orchestrator.run(force_anomaly=force_anomaly)
    report["checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return report


@app.get("/monitor/anomaly")
def monitor_anomaly():
    """Convenience endpoint that always forces an anomaly — useful for demos."""
    report = orchestrator.run(force_anomaly=True)
    report["checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return report


# ── HITL Approval Endpoints ──────────────────────────────────────────────────

@app.get("/monitor/pending")
def get_pending_approvals():
    """List all incidents currently awaiting human approval."""
    pending = orchestrator.get_pending_approvals()
    return {
        "count": len(pending),
        "pending_incidents": pending,
    }


@app.post("/monitor/approve/{incident_id}")
def approve_incident(incident_id: str):
    """Approve a pending HIGH/CRITICAL incident for healing execution."""
    result = orchestrator.approve(incident_id)

    if result.get("status") == "approved":
        # Update monitoring stats
        if result.get("healing", {}).get("recovery_success"):
            monitor_state["total_healed"] += 1

        # Add to history
        monitor_state["history"].insert(0, {
            "anomaly_detected": True,
            "monitoring_report": result.get("monitoring_report", {}),
            "diagnosis": result.get("diagnosis"),
            "decision": result.get("decision"),
            "healing": result.get("healing"),
            "timeline": result.get("timeline"),
            "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "approved_by_human": True,
        })
        if len(monitor_state["history"]) > MAX_HISTORY:
            monitor_state["history"] = monitor_state["history"][:MAX_HISTORY]

    return result


# ── LLM Router Status ────────────────────────────────────────────────────────

@app.get("/llm/status")
def llm_router_status():
    """Get the status of all LLM providers in the round-robin router."""
    try:
        from utils.llm_router import get_router
        router = get_router()
        return router.get_status()
    except Exception as e:
        return {"error": str(e), "total_providers": 0, "providers": []}


@app.get("/ollama/status")
def ollama_status():
    """Check if Ollama is running locally and list available models."""
    import httpx
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
    try:
        resp = httpx.get(f"{ollama_base}/api/tags", timeout=3)
        if resp.status_code == 200:
            models = resp.json().get("models", [])
            model_names = [m["name"] for m in models]
            return {
                "ollama_running": True,
                "base_url": ollama_base,
                "configured_model": ollama_model,
                "model_available": any(m.startswith(ollama_model) for m in model_names),
                "available_models": model_names,
                "total_models": len(models),
            }
        return {"ollama_running": False, "error": f"Unexpected status: {resp.status_code}"}
    except Exception:
        return {
            "ollama_running": False,
            "base_url": ollama_base,
            "configured_model": ollama_model,
            "help": "Install Ollama from https://ollama.com then run: ollama pull " + ollama_model,
        }


@app.get("/ollama/test")
def ollama_test(prompt: str = Query(default="Say hello in one sentence.")):
    """Send a test prompt to Ollama to verify it works end-to-end."""
    try:
        from utils.llm_router import get_router
        router = get_router()
        response = router.call_llm(
            system_prompt="You are a helpful assistant. Be brief.",
            user_prompt=prompt,
            max_tokens=100,
            temperature=0.5,
        )
        return {"success": True, "response": response}
    except Exception as e:
        return {"success": False, "error": str(e)}

# ── Observability Signal #2: Logs ─────────────────────────────────────────────

@app.get("/logs")
def get_logs(limit: int = 50):
    """Get recent distributed infrastructure logs."""
    try:
        from utils.log_analyzer import get_recent_logs
        return {"logs": get_recent_logs(limit)}
    except Exception as e:
        return {"error": str(e), "logs": []}


@app.get("/logs/errors")
def get_log_errors():
    """Get clustered error summary from distributed logs."""
    try:
        from utils.log_analyzer import get_error_summary
        return get_error_summary()
    except Exception as e:
        return {"error": str(e)}


@app.get("/logs/analyze")
def analyze_logs():
    """Use LLM to analyze error logs and identify root cause."""
    try:
        from utils.log_analyzer import analyze_logs_with_llm
        return analyze_logs_with_llm()
    except Exception as e:
        return {"error": str(e)}


# ── Observability Signal #3: Traces ───────────────────────────────────────────

@app.get("/traces")
def get_traces(limit: int = 20):
    """Get recent distributed request traces."""
    try:
        from utils.trace_analyzer import get_recent_traces, analyze_traces
        return {
            "traces": get_recent_traces(limit),
            "analysis": analyze_traces(),
        }
    except Exception as e:
        return {"error": str(e)}


# ── Dependency Graph ──────────────────────────────────────────────────────────

@app.get("/graph")
def get_dependency_graph():
    """Get the full dependency graph with health states."""
    try:
        from utils.dependency_graph import get_graph_data
        return get_graph_data()
    except Exception as e:
        return {"error": str(e)}


@app.get("/graph/root-cause/{node_id}")
def find_graph_root_cause(node_id: str):
    """Run graph traversal to find root cause from a symptomatic node."""
    try:
        from utils.dependency_graph import find_root_cause
        return find_root_cause(node_id)
    except Exception as e:
        return {"error": str(e)}


# ── Chaos Engineering ─────────────────────────────────────────────────────────

@app.get("/chaos/types")
def get_chaos_types():
    """List available chaos experiment types."""
    try:
        from utils.chaos_engine import get_available_chaos_types
        return {"chaos_types": get_available_chaos_types()}
    except Exception as e:
        return {"error": str(e)}


@app.get("/chaos/run/{chaos_type}")
def run_chaos(chaos_type: str, duration: int = 15):
    """Run a chaos engineering experiment."""
    try:
        from utils.chaos_engine import run_chaos_experiment
        return run_chaos_experiment(chaos_type, duration_seconds=duration)
    except Exception as e:
        return {"error": str(e)}


@app.get("/chaos/history")
def chaos_history():
    """Get history of all chaos experiments."""
    try:
        from utils.chaos_engine import get_chaos_history
        return {"experiments": get_chaos_history()}
    except Exception as e:
        return {"error": str(e)}
