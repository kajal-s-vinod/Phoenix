"""
utils/incident_memory.py
Incident Memory — lightweight RAG-lite learning loop.

Stores past incidents in a JSON file so the LLM can reference
previous root causes when diagnosing new anomalies. This gives
the system a "learning" capability without needing a vector DB.
"""

import json
import os
import time
import threading
from typing import Optional

# Store incidents in the project root
_MEMORY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "incident_history.json")
_lock = threading.Lock()
_MAX_INCIDENTS = 50  # ring buffer size


def _load_memory() -> list[dict]:
    """Load incident history from disk."""
    try:
        if os.path.exists(_MEMORY_FILE):
            with open(_MEMORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        pass
    return []


def _save_memory(incidents: list[dict]):
    """Persist incident history to disk."""
    try:
        with open(_MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(incidents[-_MAX_INCIDENTS:], f, indent=2, default=str)
    except IOError as e:
        print(f"[Incident Memory] Warning: Could not save memory: {e}")


def save_incident(report: dict):
    """
    Save a completed incident to the memory store.
    Extracts key fields from the full pipeline report.
    """
    monitoring = report.get("monitoring_report", {})
    diagnosis = report.get("diagnosis", {})
    healing = report.get("healing", {})
    decision = report.get("decision", {})

    # Only save incidents where an anomaly was detected
    if not report.get("anomaly_detected", False):
        return

    incident = {
        "timestamp": time.time(),
        "anomaly_type": monitoring.get("anomaly_type", "Unknown"),
        "severity": monitoring.get("overall_severity", "UNKNOWN"),
        "root_cause": diagnosis.get("root_cause", "Unknown"),
        "affected_components": diagnosis.get("affected_components", []),
        "confidence": diagnosis.get("confidence", "UNKNOWN"),
        "selected_action": decision.get("selected_solution", {}).get("action", "N/A"),
        "recovery_success": healing.get("recovery_success", False),
        "provider": diagnosis.get("provider", "Unknown"),
        "metrics_snapshot": monitoring.get("metrics_snapshot", {}),
    }

    with _lock:
        memory = _load_memory()
        memory.append(incident)
        _save_memory(memory)

    print(f"[Incident Memory] Saved incident: {incident['anomaly_type']} "
          f"(Total: {len(memory)} incidents in memory)")


def get_similar_incidents(anomaly_type: str, limit: int = 3) -> list[dict]:
    """
    Retrieve past incidents that match the given anomaly type.
    Returns the most recent matching incidents (up to `limit`).
    """
    with _lock:
        memory = _load_memory()

    # Filter by exact anomaly type match
    matching = [inc for inc in memory if inc.get("anomaly_type") == anomaly_type]

    # If no exact match, try partial matching
    if not matching and anomaly_type:
        keywords = anomaly_type.lower().split()
        matching = [
            inc for inc in memory
            if any(kw in inc.get("anomaly_type", "").lower() for kw in keywords)
        ]

    # Return most recent matches
    return matching[-limit:]


def get_memory_stats() -> dict:
    """Return statistics about the incident memory for the dashboard."""
    with _lock:
        memory = _load_memory()

    if not memory:
        return {"total_incidents": 0, "anomaly_types": {}, "success_rate": 0}

    # Count by anomaly type
    type_counts = {}
    successes = 0
    for inc in memory:
        atype = inc.get("anomaly_type", "Unknown")
        type_counts[atype] = type_counts.get(atype, 0) + 1
        if inc.get("recovery_success"):
            successes += 1

    return {
        "total_incidents": len(memory),
        "anomaly_types": type_counts,
        "success_rate": round(successes / len(memory) * 100, 1) if memory else 0,
        "oldest": memory[0].get("timestamp", 0) if memory else 0,
        "newest": memory[-1].get("timestamp", 0) if memory else 0,
    }
