"""
agents/solution_agent.py
Solution Agent — uses an LLM (via round-robin router) to generate recovery strategies.
"""

import json
from utils.llm_router import get_router


class SolutionAgent:
    """
    LLM-powered agent that proposes multiple concrete recovery strategies
    ranked by estimated effectiveness and risk.
    Uses the round-robin LLM Router to distribute across providers.
    """

    SYSTEM_PROMPT = (
        "You are an expert infrastructure automation engineer. "
        "Respond ONLY with a valid JSON object — no markdown, no text outside JSON. "
        "Use this exact schema:\n"
        "{\n"
        '  "solutions": [\n'
        "    {\n"
        '      "id": 1,\n'
        '      "action": "<short action title>",\n'
        '      "description": "<what this does and why>",\n'
        '      "steps": ["<step 1>", "<step 2>", "<step 3>"],\n'
        '      "estimated_recovery_time_minutes": <integer>,\n'
        '      "risk_level": "<LOW|MEDIUM|HIGH>",\n'
        '      "effectiveness_score": <0.0-1.0>\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Provide exactly 3 solutions ordered from most to least recommended."
    )

    def generate_solutions(self, diagnosis: dict, monitoring_report: dict) -> dict:
        """
        Given a diagnosis, propose 3 ranked recovery strategies.
        """
        prompt = self._build_prompt(diagnosis, monitoring_report)

        try:
            router = get_router()
            raw = router.call_llm(
                system_prompt=self.SYSTEM_PROMPT,
                user_prompt=prompt,
                max_tokens=900,
                temperature=0.3,
            )

            try:
                result = json.loads(raw)
            except json.JSONDecodeError:
                result = {
                    "solutions": [
                        {
                            "id": 1,
                            "action": "Manual Investigation Required",
                            "description": "LLM output could not be parsed. Manual intervention needed.",
                            "steps": ["Review system logs", "Contact on-call engineer"],
                            "estimated_recovery_time_minutes": 30,
                            "risk_level": "MEDIUM",
                            "effectiveness_score": 0.5,
                        }
                    ]
                }
            result["raw_llm_response"] = raw
            result["provider"] = self._get_last_provider_name()

        except Exception as e:
            # INTERNET DOWN OR ALL PROVIDERS EXHAUSTED -> OFFLINE FALLBACK
            print(f"[Solution Agent] LLM Router failed ({e}). Using offline Python heuristics.")
            from utils.offline_fallback import get_offline_solutions
            # Extract anomaly_type from the monitoring report if possible
            anomalies = monitoring_report.get("overview", {}).get("anomalies_detected", [])
            anomaly_type = anomalies[0] if anomalies else "Unknown"
            result = get_offline_solutions(anomaly_type)
            result["provider"] = "Offline Python Heuristic"
            result["raw_llm_response"] = "Internet/API unavailable. Generated via local Python rules."

        return result

    def _build_prompt(self, diagnosis: dict, monitoring_report: dict) -> str:
        metrics = monitoring_report.get("metrics_snapshot", {})
        severity = monitoring_report.get("overall_severity", "UNKNOWN")

        return (
            f"Infrastructure Incident — Severity: {severity}\n\n"
            f"Root Cause: {diagnosis.get('root_cause', 'Unknown')}\n"
            f"Affected Components: {', '.join(diagnosis.get('affected_components', []))}\n"
            f"Technical Detail: {diagnosis.get('technical_detail', '')}\n\n"
            f"Current Metrics:\n"
            + "\n".join(f"  {k}: {v}" for k, v in metrics.items())
            + "\n\nGenerate 3 recovery strategies. Return JSON as instructed."
        )

    def _get_last_provider_name(self) -> str:
        """Get the name of the provider that was last used."""
        try:
            router = get_router()
            status = router.get_status()
            providers = status.get("providers", [])
            active = [p for p in providers if p["total_requests"] > 0]
            if active:
                return active[-1]["name"]
        except Exception:
            pass
        return "Unknown"
