"""
agents/timeline_builder.py
Timeline Builder — constructs a human-readable incident event timeline.
"""

import time
from datetime import datetime


def _ts(offset_seconds: float = 0) -> str:
    """Return a formatted timestamp offset from now."""
    return datetime.fromtimestamp(time.time() - offset_seconds).strftime(
        "%H:%M:%S"
    )


class TimelineBuilder:
    """
    Assembles a structured incident timeline from all agent outputs.
    """

    def build(
        self,
        metrics_dict: dict,
        monitoring_report: dict,
        diagnosis: dict,
        solutions_report: dict,
        decision_report: dict,
        healing_result: dict,
    ) -> dict:

        events = []
        base_time = time.time()

        # T-0: Metrics generated
        events.append({
            "timestamp": _ts(60),
            "phase": "DETECTION",
            "agent": "Metrics Generator",
            "event": "Infrastructure metrics snapshot collected.",
            "detail": (
                f"CPU: {metrics_dict.get('cpu_usage')}% | "
                f"Memory: {metrics_dict.get('memory_usage')}% | "
                f"Latency: {metrics_dict.get('api_latency_ms')} ms"
            ),
            "icon": "📊",
        })

        # T-1: Monitoring Agent
        is_anomaly = monitoring_report.get("is_anomaly", False)
        violations = monitoring_report.get("violations", [])
        events.append({
            "timestamp": _ts(55),
            "phase": "DETECTION",
            "agent": "Monitoring Agent",
            "event": (
                f"🚨 ANOMALY DETECTED — {len(violations)} threshold violation(s)."
                if is_anomaly
                else "✅ All metrics within normal range."
            ),
            "detail": (
                f"Severity: {monitoring_report.get('overall_severity')} | "
                + ", ".join(
                    f"{v['metric']} @ {v['value']} (>{v['threshold']})"
                    for v in violations
                )
                if violations
                else "System healthy."
            ),
            "icon": "🔍",
        })

        if not is_anomaly:
            return {"events": events, "incident_id": None, "summary": "No incident detected."}

        incident_id = f"INC-{int(base_time) % 100000}"

        # T-2: Diagnosis Agent
        events.append({
            "timestamp": _ts(45),
            "phase": "DIAGNOSIS",
            "agent": "Diagnosis Agent",
            "event": f"Root cause identified: {diagnosis.get('root_cause', 'Unknown')}",
            "detail": (
                f"Confidence: {diagnosis.get('confidence')} | "
                f"Components: {', '.join(diagnosis.get('affected_components', []))}"
            ),
            "icon": "🧠",
        })

        # T-3: Solution Agent
        num_solutions = len(solutions_report.get("solutions", []))
        events.append({
            "timestamp": _ts(30),
            "phase": "REMEDIATION",
            "agent": "Solution Agent",
            "event": f"{num_solutions} recovery strategies generated.",
            "detail": " | ".join(
                s.get("action", "") for s in solutions_report.get("solutions", [])
            ),
            "icon": "💡",
        })

        # T-4: Decision Agent
        selected = decision_report.get("selected_solution", {})
        events.append({
            "timestamp": _ts(20),
            "phase": "REMEDIATION",
            "agent": "Decision Agent",
            "event": f"Recovery action selected: '{selected.get('action', 'N/A')}'",
            "detail": decision_report.get("decision_rationale", ""),
            "icon": "⚖️",
        })

        # T-5: Healing Agent
        healing_status = healing_result.get("status", "UNKNOWN")
        events.append({
            "timestamp": _ts(5),
            "phase": "HEALING",
            "agent": "Healing Agent",
            "event": f"Recovery action applied — Status: {healing_status}",
            "detail": healing_result.get("message", ""),
            "icon": "🔧",
        })

        # T-6: Resolution
        events.append({
            "timestamp": _ts(0),
            "phase": "RESOLUTION",
            "agent": "PHOENIX Orchestrator",
            "event": (
                "✅ Incident resolved. System stabilized."
                if healing_result.get("recovery_success")
                else "⚠️ Incident partially resolved. Monitoring continues."
            ),
            "detail": (
                f"Incident ID: {incident_id} | "
                f"Total response time: ~60 seconds (simulated)"
            ),
            "icon": "🌅",
        })

        return {
            "incident_id": incident_id,
            "events": events,
            "total_events": len(events),
            "resolution_status": (
                "RESOLVED" if healing_result.get("recovery_success") else "MONITORING"
            ),
            "summary": (
                f"Incident {incident_id}: {diagnosis.get('root_cause', 'Unknown issue')} "
                f"detected, diagnosed, and {'resolved' if healing_result.get('recovery_success') else 'partially mitigated'} "
                f"via '{selected.get('action', 'automated action')}'."
            ),
        }
