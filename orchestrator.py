"""
orchestrator.py
PHOENIX Orchestrator — coordinates the full multi-agent pipeline.
Supports Human-in-the-Loop (HITL) approval for HIGH/CRITICAL severity incidents.
"""

import time
from utils.metrics_generator import get_current_metrics, metrics_to_dict
from agents import (
    MonitoringAgent,
    DiagnosisAgent,
    SolutionAgent,
    DecisionAgent,
    HealingAgent,
    TimelineBuilder,
)


class PhoenixOrchestrator:
    """
    Coordinates all agents in sequence and returns the complete
    incident report as a single structured payload.
    Supports HITL: HIGH/CRITICAL incidents pause for human approval.
    """

    # Severity levels that require human approval before healing
    HITL_SEVERITIES = {"HIGH", "CRITICAL"}

    def __init__(self):
        self.monitoring = MonitoringAgent()
        self.diagnosis = DiagnosisAgent()
        self.solution = SolutionAgent()
        self.decision = DecisionAgent()
        self.healing = HealingAgent()
        self.timeline = TimelineBuilder()

        # Pending approvals store: incident_id -> incident data
        self.pending_approvals: dict[str, dict] = {}

    def run(self, force_anomaly: bool = False) -> dict:
        """Execute the full agent pipeline and return the incident report."""

        # Step 1: Generate metrics
        metrics = get_current_metrics(force_anomaly=force_anomaly)
        metrics_dict = metrics_to_dict(metrics)

        # Step 1.5: Feed metrics to predictive engine
        predictions = []
        try:
            from utils.predictive_engine import get_predictive_engine
            engine = get_predictive_engine()
            engine.feed(metrics_dict)
            predictions = engine.predict()
        except Exception:
            pass

        # Step 2: Monitoring Agent — detect anomalies
        monitoring_report = self.monitoring.analyze(metrics)

        # Step 2.5: Update infrastructure map
        try:
            from utils.infra_map import update_node_health
            update_node_health(
                anomaly_type=monitoring_report.get("anomaly_type"),
                severity=monitoring_report.get("overall_severity", "NONE"),
            )
        except Exception:
            pass

        # Step 2.6: Generate distributed logs (Observability Signal #2)
        try:
            from utils.log_analyzer import generate_log_batch
            anomaly = monitoring_report.get("anomaly_type")
            scenario_map = {
                "CPU Spike": "cpu_spike",
                "Memory Leak": "memory_leak",
                "Disk I/O Saturation": "disk_full",
                "Cascading Failure": "db_connection_leak",
            }
            scenario = scenario_map.get(anomaly) if monitoring_report["is_anomaly"] else None
            generate_log_batch(inject_scenario=scenario)
        except Exception:
            pass

        # Step 2.7: Generate distributed traces (Observability Signal #3)
        try:
            from utils.trace_analyzer import generate_trace
            bottleneck = None
            if monitoring_report["is_anomaly"]:
                bottleneck_map = {
                    "CPU Spike": "api_server",
                    "Memory Leak": "api_server",
                    "High API Latency": "payment_service",
                    "Disk I/O Saturation": "database",
                }
                bottleneck = bottleneck_map.get(monitoring_report.get("anomaly_type"))
            for _ in range(3):  # Generate 3 traces per cycle
                generate_trace(inject_bottleneck=bottleneck)
        except Exception:
            pass

        # Step 2.8: Update dependency graph
        try:
            from utils.dependency_graph import inject_failure, reset_graph
            if monitoring_report["is_anomaly"]:
                graph_map = {
                    "CPU Spike": "api_server",
                    "Memory Leak": "api_server",
                    "High API Latency": "api_server",
                    "Disk I/O Saturation": "database",
                    "Network Degradation": "load_balancer",
                    "Cascading Failure": "database",
                }
                target = graph_map.get(monitoring_report.get("anomaly_type"), "api_server")
                inject_failure(target)
            else:
                reset_graph()
        except Exception:
            pass

        result = {
            "metrics": metrics_dict,
            "anomaly_detected": monitoring_report["is_anomaly"],
            "monitoring_report": monitoring_report,
            "predictions": predictions,
            "diagnosis": None,
            "solutions": None,
            "decision": None,
            "healing": None,
            "timeline": None,
        }

        if not monitoring_report["is_anomaly"]:
            result["timeline"] = self.timeline.build(
                metrics_dict, monitoring_report, {}, {}, {}, {}
            )
            return result

        # Step 3: Diagnosis Agent — root cause analysis
        diagnosis = self.diagnosis.diagnose(monitoring_report)
        result["diagnosis"] = diagnosis

        # Step 4: Solution Agent — generate recovery options
        solutions = self.solution.generate_solutions(diagnosis, monitoring_report)
        result["solutions"] = solutions

        # Step 5: Decision Agent — choose best action
        decision = self.decision.decide(solutions, monitoring_report)
        result["decision"] = decision

        # Step 6: HITL Check — pause if HIGH/CRITICAL
        severity = monitoring_report.get("overall_severity", "MEDIUM")
        if severity in self.HITL_SEVERITIES:
            incident_id = f"INC-{int(time.time()) % 100000}"
            result["healing"] = {
                "status": "AWAITING_APPROVAL",
                "incident_id": incident_id,
                "severity": severity,
                "message": (
                    f"⏳ HIGH/CRITICAL incident requires human approval. "
                    f"Incident ID: {incident_id}. "
                    f"Proposed action: '{decision.get('selected_solution', {}).get('action', 'N/A')}'. "
                    f"Use the dashboard or API to approve."
                ),
            }

            # Store all data needed to resume healing
            self.pending_approvals[incident_id] = {
                "incident_id": incident_id,
                "severity": severity,
                "decision": decision,
                "monitoring_report": monitoring_report,
                "diagnosis": diagnosis,
                "solutions": solutions,
                "metrics": metrics_dict,
                "created_at": time.time(),
            }

            # Build timeline without healing
            timeline = self.timeline.build(
                metrics_dict, monitoring_report, diagnosis, solutions, decision,
                {"status": "AWAITING_APPROVAL", "incident_id": incident_id}
            )
            result["timeline"] = timeline

            print(f"[PHOENIX] ⏳ Incident {incident_id} ({severity}) paused for human approval.")

            # Send webhook alert for pending approval
            self._send_webhook_alert(result)

            return result

        # Step 7: Healing Agent — execute fix (auto-heal for LOW/MEDIUM)
        healing = self.healing.heal(decision, monitoring_report)
        result["healing"] = healing

        # Step 8: Timeline Builder
        timeline = self.timeline.build(
            metrics_dict, monitoring_report, diagnosis, solutions, decision, healing
        )
        result["timeline"] = timeline

        # Step 9: Save to Incident Memory (learning loop)
        self._save_to_memory(result)

        # Send webhook alert
        self._send_webhook_alert(result)

        return result

    def approve(self, incident_id: str) -> dict:
        """
        Approve a pending HIGH/CRITICAL incident and execute healing.
        Returns the updated incident report with healing results.
        """
        if incident_id not in self.pending_approvals:
            return {
                "status": "error",
                "message": f"Incident {incident_id} not found in pending approvals."
            }

        incident = self.pending_approvals.pop(incident_id)

        # Execute healing now that it's approved
        healing = self.healing.heal(incident["decision"], incident["monitoring_report"])
        healing["approved_by"] = "human"
        healing["approval_timestamp"] = time.time()

        # Build complete timeline
        timeline = self.timeline.build(
            incident["metrics"],
            incident["monitoring_report"],
            incident["diagnosis"],
            incident["solutions"],
            incident["decision"],
            healing,
        )

        result = {
            "status": "approved",
            "incident_id": incident_id,
            "healing": healing,
            "timeline": timeline,
            "monitoring_report": incident["monitoring_report"],
            "diagnosis": incident["diagnosis"],
            "decision": incident["decision"],
        }

        print(f"[PHOENIX] Incident {incident_id} approved by human. Healing executed.")

        # Save to Incident Memory
        self._save_to_memory(result)

        # Send webhook for approved healing
        self._send_webhook_alert(result)

        return result

    def get_pending_approvals(self) -> list[dict]:
        """Return all incidents currently awaiting human approval."""
        pending = []
        for inc_id, data in self.pending_approvals.items():
            pending.append({
                "incident_id": inc_id,
                "severity": data["severity"],
                "anomaly_type": data["monitoring_report"].get("anomaly_type", "Unknown"),
                "proposed_action": data["decision"].get("selected_solution", {}).get("action", "N/A"),
                "created_at": data["created_at"],
                "diagnosis_summary": data["diagnosis"].get("root_cause", "Unknown"),
            })
        return pending

    def _send_webhook_alert(self, report: dict):
        """Fire webhook notifications (Discord/Slack) in a background thread."""
        try:
            from utils.webhook_notifier import send_alerts_async
            send_alerts_async(report)
        except ImportError:
            pass
        except Exception as e:
            print(f"[PHOENIX] Webhook alert failed: {e}")

    def _save_to_memory(self, report: dict):
        """Save completed incident to Incident Memory for the learning loop."""
        try:
            from utils.incident_memory import save_incident
            save_incident(report)
        except ImportError:
            pass
        except Exception as e:
            print(f"[PHOENIX] Incident memory save failed: {e}")
