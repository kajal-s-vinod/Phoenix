"""
agents/diagnosis_agent.py
Diagnosis Agent — uses an LLM (via round-robin router) to reason about root causes.
"""

import json
from utils.llm_router import get_router


class DiagnosisAgent:
    """
    LLM-powered agent that analyzes infrastructure anomalies and
    produces a structured root-cause diagnosis.
    Uses the round-robin LLM Router to distribute across providers.
    """

    SYSTEM_PROMPT = (
        "You are an expert Site Reliability Engineer (SRE) diagnosing infrastructure incidents. "
        "Respond ONLY with a valid JSON object — no markdown, no explanation outside JSON. "
        "Use this exact schema:\n"
        "{\n"
        '  "root_cause": "<concise technical root cause>",\n'
        '  "affected_components": ["<component1>", "<component2>"],\n'
        '  "confidence": "<HIGH|MEDIUM|LOW>",\n'
        '  "impact_summary": "<1-2 sentence business/technical impact>",\n'
        '  "technical_detail": "<deeper technical reasoning, 2-3 sentences>",\n'
        '  "root_cause_chain": ["<top-level cause>", "<intermediate cause>", "<root cause>", "<affected system>"]\n'
        "}\n"
        "The root_cause_chain should be a causal chain from the symptom down to the root cause, "
        "like a dependency tree: e.g. [\"High CPU\", \"Process: python.exe\", \"Memory leak in worker\", \"Cache overflow\"]."
    )

    def diagnose(self, monitoring_report: dict) -> dict:
        """
        Given a monitoring report with violations, ask the LLM
        to identify the most likely root cause.
        """
        violations = monitoring_report.get("violations", [])
        metrics = monitoring_report.get("metrics_snapshot", {})
        anomaly_type = monitoring_report.get("anomaly_type", "Unknown")

        prompt = self._build_prompt(violations, metrics, anomaly_type)

        try:
            router = get_router()
            raw = router.call_llm(
                system_prompt=self.SYSTEM_PROMPT,
                user_prompt=prompt,
                max_tokens=600,
                temperature=0.3,
            )
            
            try:
                result = json.loads(raw)
            except json.JSONDecodeError:
                result = {
                    "root_cause": "Unable to parse LLM response — raw output attached.",
                    "affected_components": ["Unknown"],
                    "confidence": "LOW",
                    "impact_summary": raw[:200],
                    "technical_detail": "",
                }
            result["raw_llm_response"] = raw
            result["provider"] = self._get_last_provider_name()

        except Exception as e:
            # INTERNET DOWN OR ALL PROVIDERS EXHAUSTED -> OFFLINE FALLBACK
            print(f"[Diagnosis Agent] LLM Router failed ({e}). Using offline Python heuristics.")
            from utils.offline_fallback import get_offline_diagnosis
            result = get_offline_diagnosis(anomaly_type, violations)
            result["provider"] = "Offline Python Heuristic"
            result["raw_llm_response"] = "Internet/API unavailable. Generated via local Python rules."

        return result

    def _build_prompt(self, violations: list, metrics: dict, anomaly_type: str) -> str:
        violation_lines = "\n".join(
            f"  - {v['metric']}: {v['value']} (threshold: {v['threshold']}, "
            f"excess: +{v['excess_pct']}%, severity: {v['severity']})"
            for v in violations
        )
        metric_lines = "\n".join(
            f"  {k}: {v}" for k, v in metrics.items()
        )

        # RAG-lite: inject past incident context from Incident Memory
        past_context = ""
        try:
            from utils.incident_memory import get_similar_incidents
            similar = get_similar_incidents(anomaly_type, limit=3)
            if similar:
                past_lines = []
                for i, inc in enumerate(similar, 1):
                    past_lines.append(
                        f"  {i}. Type: {inc.get('anomaly_type')}, "
                        f"Root Cause: {inc.get('root_cause', 'N/A')}, "
                        f"Fix: {inc.get('selected_action', 'N/A')}, "
                        f"Recovered: {inc.get('recovery_success', False)}"
                    )
                past_context = (
                    f"\n\nSimilar past incidents from memory ({len(similar)} found):\n"
                    + "\n".join(past_lines)
                    + "\nUse these as additional context to improve your diagnosis."
                )
        except Exception:
            pass

        # Process-level intelligence: inject top CPU/memory processes
        process_context = ""
        try:
            from utils.process_inspector import get_process_for_diagnosis
            process_context = "\n\nProcess-level data:\n" + get_process_for_diagnosis()
        except Exception:
            pass

        # Log Intelligence: inject clustered error log analysis
        log_context = ""
        try:
            from utils.log_analyzer import get_error_summary
            error_sum = get_error_summary()
            if error_sum.get("total_errors", 0) > 0:
                log_lines = [f"\nLog Intelligence ({error_sum['total_errors']} errors across {len(error_sum['services_affected'])} services):"]
                for svc, data in error_sum.get("clusters", {}).items():
                    log_lines.append(f"  [{svc.upper()}] {data['total_errors']} errors:")
                    for e in data.get("top_errors", [])[:2]:
                        log_lines.append(f"    - [{e['count']}x] {e['message']}")
                log_context = "\n".join(log_lines)
        except Exception:
            pass

        # Distributed Trace Analysis: inject trace bottleneck data
        trace_context = ""
        try:
            from utils.trace_analyzer import get_trace_for_diagnosis
            trace_context = "\n\n" + get_trace_for_diagnosis()
        except Exception:
            pass

        # Dependency Graph: inject graph traversal root cause data
        graph_context = ""
        try:
            from utils.dependency_graph import get_graph_for_diagnosis
            graph_context = "\n\n" + get_graph_for_diagnosis()
        except Exception:
            pass

        return (
            f"An infrastructure anomaly has been detected.\n\n"
            f"Injected anomaly label (for context): {anomaly_type}\n\n"
            f"Threshold violations:\n{violation_lines}\n\n"
            f"Full metrics snapshot:\n{metric_lines}"
            f"{process_context}"
            f"{log_context}"
            f"{trace_context}"
            f"{graph_context}"
            f"{past_context}\n\n"
            "Diagnose the root cause of this incident. Return a JSON object as instructed."
        )

    def _get_last_provider_name(self) -> str:
        """Get the name of the provider that was last used."""
        try:
            router = get_router()
            status = router.get_status()
            # Find the provider with the most recent request
            providers = status.get("providers", [])
            active = [p for p in providers if p["total_requests"] > 0]
            if active:
                return active[-1]["name"]
        except Exception:
            pass
        return "Unknown"
