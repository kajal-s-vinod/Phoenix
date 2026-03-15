"""
agents/monitoring_agent.py
Monitoring Agent — detects anomalies using threshold-based logic + Z-score statistics.
"""

from utils.metrics_generator import InfrastructureMetrics, THRESHOLDS
from utils.anomaly_detector import get_detector


class MonitoringAgent:
    """
    Continuously monitors infrastructure metrics and flags anomalies
    when any metric breaches its defined threshold OR shows statistical
    deviation (Z-score) from the rolling baseline.
    """

    def __init__(self):
        self.thresholds = THRESHOLDS
        self.detector = get_detector()

    def analyze(self, metrics: InfrastructureMetrics) -> dict:
        """
        Evaluate metrics against thresholds AND statistical Z-scores.
        Returns a structured report with anomaly flags and severity.
        """
        violations = []

        checks = {
            "cpu_usage": metrics.cpu_usage,
            "memory_usage": metrics.memory_usage,
            "api_latency_ms": metrics.api_latency_ms,
            "disk_io_mbps": metrics.disk_io_mbps,
            "network_errors": metrics.network_errors,
        }

        # --- Threshold-based detection ---
        for metric_name, value in checks.items():
            threshold = self.thresholds[metric_name]
            if value > threshold:
                severity = self._compute_severity(value, threshold)
                violations.append({
                    "metric": metric_name,
                    "value": round(value, 2),
                    "threshold": threshold,
                    "excess_pct": round(((value - threshold) / threshold) * 100, 1),
                    "severity": severity,
                    "detection": "threshold",
                })

        # --- Z-score statistical detection ---
        self.detector.feed(checks)
        z_anomalies = self.detector.detect(checks)

        for za in z_anomalies:
            # Avoid duplicates: only add if not already flagged by threshold
            already_flagged = any(v["metric"] == za["metric"] for v in violations)
            if not already_flagged:
                violations.append({
                    "metric": za["metric"],
                    "value": za["value"],
                    "threshold": self.thresholds.get(za["metric"], 0),
                    "excess_pct": round(abs(za["z_score"]) * 100 / 2, 1),
                    "severity": za["severity"],
                    "detection": "z-score",
                    "z_score": za["z_score"],
                    "rolling_mean": za["rolling_mean"],
                })

        is_anomaly = len(violations) > 0
        overall_severity = self._overall_severity(violations)

        # Infer anomaly type from real violations if not injected
        anomaly_type = metrics.anomaly_type
        if is_anomaly and not anomaly_type:
            if len(violations) > 1:
                anomaly_type = "Cascading Failure"
            else:
                mapping = {
                    "cpu_usage": "CPU Spike",
                    "memory_usage": "Memory Leak",
                    "api_latency_ms": "High API Latency",
                    "disk_io_mbps": "Disk I/O Saturation",
                    "network_errors": "Network Degradation"
                }
                anomaly_type = mapping.get(violations[0]["metric"], "Unknown Anomaly")

        return {
            "is_anomaly": is_anomaly,
            "violations": violations,
            "overall_severity": overall_severity,
            "metrics_snapshot": {
                "cpu_usage": round(metrics.cpu_usage, 2),
                "memory_usage": round(metrics.memory_usage, 2),
                "api_latency_ms": round(metrics.api_latency_ms, 2),
                "disk_io_mbps": round(metrics.disk_io_mbps, 2),
                "network_errors": metrics.network_errors,
            },
            "anomaly_type": anomaly_type,
        }

    def _compute_severity(self, value: float, threshold: float) -> str:
        ratio = value / threshold
        if ratio >= 1.15:
            return "CRITICAL"
        elif ratio >= 1.08:
            return "HIGH"
        elif ratio >= 1.02:
            return "MEDIUM"
        return "LOW"

    def _overall_severity(self, violations: list) -> str:
        if not violations:
            return "NONE"
        levels = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        max_level = max(levels.get(v["severity"], 0) for v in violations)
        return {1: "LOW", 2: "MEDIUM", 3: "HIGH", 4: "CRITICAL"}.get(max_level, "NONE")
