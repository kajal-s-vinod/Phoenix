"""
agents/decision_agent.py
Decision Agent — selects the optimal recovery strategy using scoring logic.
Now includes self-improving healing: boosts solutions that worked in the past.
"""


class DecisionAgent:
    """
    Scores and selects the best recovery action from the solution list.
    Prioritizes high effectiveness with low risk and fast recovery time.
    Self-improving: checks incident memory for past solution success rates.
    """

    RISK_PENALTY = {"LOW": 0.0, "MEDIUM": 0.1, "HIGH": 0.25}
    SEVERITY_TIME_BUDGET = {
        "CRITICAL": 10,
        "HIGH": 20,
        "MEDIUM": 45,
        "LOW": 120,
        "NONE": 999,
    }

    def decide(self, solutions_report: dict, monitoring_report: dict) -> dict:
        solutions = solutions_report.get("solutions", [])
        if not solutions:
            return {"error": "No solutions available", "selected": None}

        severity = monitoring_report.get("overall_severity", "MEDIUM")
        anomaly_type = monitoring_report.get("anomaly_type", "Unknown")
        time_budget = self.SEVERITY_TIME_BUDGET.get(severity, 45)

        # Self-improving: get past success data from incident memory
        past_success = self._get_historical_success(anomaly_type)

        scored = []
        for sol in solutions:
            score = self._score(sol, time_budget)

            # Boost score if this action has succeeded in the past
            action_name = sol.get("action", "").lower()
            history_boost = 0.0
            for past in past_success:
                if any(word in action_name for word in past.get("action", "").lower().split()):
                    if past.get("success"):
                        history_boost = 0.15  # Boost successful past actions
                    else:
                        history_boost = -0.05  # Penalize failed past actions
                    break

            final_score = score + history_boost
            scored.append({
                **sol,
                "decision_score": round(final_score, 4),
                "history_boost": round(history_boost, 4),
            })

        scored.sort(key=lambda x: x["decision_score"], reverse=True)
        winner = scored[0]

        rationale = (
            f"Selected '{winner['action']}' with decision score {winner['decision_score']} "
            f"(effectiveness: {winner['effectiveness_score']}, "
            f"risk: {winner['risk_level']}, "
            f"ETA: {winner['estimated_recovery_time_minutes']} min). "
            f"Severity '{severity}' allows up to {time_budget} min recovery window."
        )

        if winner.get("history_boost", 0) > 0:
            rationale += " [BOOSTED by past success from incident memory]"
        elif winner.get("history_boost", 0) < 0:
            rationale += " [PENALIZED by past failure from incident memory]"

        return {
            "selected_solution": winner,
            "all_scored": scored,
            "decision_rationale": rationale,
            "learning_applied": any(s.get("history_boost", 0) != 0 for s in scored),
        }

    def _score(self, solution: dict, time_budget: int) -> float:
        effectiveness = float(solution.get("effectiveness_score", 0.5))
        risk_penalty = self.RISK_PENALTY.get(solution.get("risk_level", "MEDIUM"), 0.1)
        eta = solution.get("estimated_recovery_time_minutes", 30)

        # Normalize ETA within time budget: faster = higher score
        time_score = max(0, 1.0 - (eta / max(time_budget, 1)) * 0.5)

        return (effectiveness * 0.6) + (time_score * 0.3) - (risk_penalty * 0.1)

    def _get_historical_success(self, anomaly_type: str) -> list[dict]:
        """Query incident memory for past solutions and their success rates."""
        try:
            from utils.incident_memory import get_similar_incidents
            similar = get_similar_incidents(anomaly_type, limit=5)
            return [
                {"action": inc.get("selected_action", ""), "success": inc.get("recovery_success", False)}
                for inc in similar
            ]
        except Exception:
            return []

