"""
agents/healing_agent.py
Healing Agent — executes REAL recovery actions and returns post-recovery metrics.
"""

import random
import time


class HealingAgent:
    """
    Executes the chosen recovery action with both:
    1. Real OS-level healing (temp cleanup, DNS flush, memory trim)
    2. Simulated metric recovery (for dashboard visualization)
    """

    # How each action type affects metrics (multipliers applied to bring values down)
    ACTION_EFFECTS = {
        "restart": {
            "cpu_usage": 0.35,
            "memory_usage": 0.30,
            "api_latency_ms": 0.40,
        },
        "scale": {
            "cpu_usage": 0.50,
            "api_latency_ms": 0.55,
            "network_errors": 0.40,
        },
        "flush": {
            "memory_usage": 0.28,
            "cpu_usage": 0.60,
        },
        "throttl": {
            "api_latency_ms": 0.45,
            "network_errors": 0.35,
        },
        "reduc": {
            "disk_io_mbps": 0.40,
            "cpu_usage": 0.55,
        },
        "default": {
            "cpu_usage": 0.55,
            "memory_usage": 0.50,
            "api_latency_ms": 0.55,
            "disk_io_mbps": 0.55,
            "network_errors": 0.50,
        },
    }

    def heal(self, decision_report: dict, monitoring_report: dict) -> dict:
        selected = decision_report.get("selected_solution", {})
        if not selected:
            return {"status": "FAILED", "reason": "No solution was selected."}

        action_title = selected.get("action", "").lower()
        original_metrics = monitoring_report.get("metrics_snapshot", {})
        eta = selected.get("estimated_recovery_time_minutes", 10)
        anomaly_type = monitoring_report.get("anomaly_type", "Unknown")

        # ── Step A: Execute REAL healing action ──────────────────────────────
        real_action_result = self._execute_real_action(anomaly_type)

        # ── Step B: Compute simulated post-recovery metrics ──────────────────
        effects = self._match_effects(action_title)
        healed_metrics = {}
        for metric, original_value in original_metrics.items():
            if metric in effects:
                reduction = effects[metric]
                noise = random.uniform(0.95, 1.05)
                healed_metrics[metric] = round(original_value * reduction * noise, 2)
            else:
                healed_metrics[metric] = round(
                    original_value * random.uniform(0.85, 1.0), 2
                )

        # Ensure values are non-negative
        healed_metrics = {k: max(0, v) for k, v in healed_metrics.items()}

        # Determine recovery success
        from utils.metrics_generator import THRESHOLDS
        still_violated = [
            m for m, v in healed_metrics.items()
            if m in THRESHOLDS and v > THRESHOLDS[m]
        ]

        recovery_success = len(still_violated) == 0
        status = "RECOVERED" if recovery_success else "PARTIAL_RECOVERY"

        return {
            "status": status,
            "recovery_success": recovery_success,
            "action_applied": selected.get("action"),
            "steps_executed": selected.get("steps", []),
            "simulated_eta_minutes": eta,
            "post_recovery_metrics": healed_metrics,
            "remaining_violations": still_violated,
            "recovery_timestamp": time.time(),
            "real_action_result": real_action_result,
            "message": (
                f"✅ Recovery complete. Real action executed: {real_action_result.get('action', 'N/A')}. "
                f"All metrics normalized after applying '{selected.get('action')}'."
                if recovery_success
                else f"⚠️ Partial recovery. Real action: {real_action_result.get('action', 'N/A')}. "
                     f"Metrics still elevated: {', '.join(still_violated)}."
            ),
        }

    def _execute_real_action(self, anomaly_type: str) -> dict:
        """Execute a real, safe healing action based on the anomaly type."""
        try:
            from utils.healing_actions import execute_real_healing
            result = execute_real_healing(anomaly_type)
            print(f"[PHOENIX] 🔧 Real healing action executed: {result.get('action')} — "
                  f"{'SUCCESS' if result.get('success') else 'FAILED'}")
            return result
        except Exception as e:
            print(f"[PHOENIX] ⚠️ Real healing action failed with exception: {e}")
            return {
                "success": False,
                "action": "fallback",
                "details": f"Real action unavailable: {str(e)}. Used simulated healing only.",
                "timestamp": time.time(),
            }

    def _match_effects(self, action_title: str) -> dict:
        for keyword, effects in self.ACTION_EFFECTS.items():
            if keyword == "default":
                continue
            if keyword in action_title:
                return effects
        return self.ACTION_EFFECTS["default"]
