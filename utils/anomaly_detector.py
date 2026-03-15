"""
utils/anomaly_detector.py
Statistical Anomaly Detection — Z-Score based real anomaly detection.

Uses a rolling window of recent metric readings to compute Z-scores.
If a metric deviates more than 2 standard deviations from the rolling
mean, it is flagged as a statistical anomaly. This works on REAL
psutil data, not just injected spikes.
"""

import math
from collections import deque
from typing import Optional
import threading


class AnomalyDetector:
    """
    Lightweight statistical anomaly detector using Z-scores
    over a rolling window of recent metric readings.
    """

    def __init__(self, window_size: int = 20, z_threshold: float = 2.0):
        self.window_size = window_size
        self.z_threshold = z_threshold
        self._lock = threading.Lock()

        # Rolling windows for each metric
        self._windows: dict[str, deque] = {
            "cpu_usage": deque(maxlen=window_size),
            "memory_usage": deque(maxlen=window_size),
            "api_latency_ms": deque(maxlen=window_size),
            "disk_io_mbps": deque(maxlen=window_size),
            "network_errors": deque(maxlen=window_size),
        }

    def feed(self, metrics: dict):
        """Add a new set of metric readings to the rolling windows."""
        with self._lock:
            for key in self._windows:
                if key in metrics:
                    self._windows[key].append(float(metrics[key]))

    def _compute_z_score(self, values: deque, current: float) -> Optional[float]:
        """Compute the Z-score of the current value against the window."""
        if len(values) < 5:  # Need at least 5 readings for a meaningful Z-score
            return None

        n = len(values)
        mean = sum(values) / n
        variance = sum((x - mean) ** 2 for x in values) / n
        std_dev = math.sqrt(variance)

        if std_dev == 0:
            return 0.0

        return (current - mean) / std_dev

    def detect(self, current_metrics: dict) -> list[dict]:
        """
        Detect anomalies by computing Z-scores for each metric.
        Returns a list of statistically anomalous metrics.
        """
        anomalies = []

        with self._lock:
            for key, window in self._windows.items():
                if key not in current_metrics:
                    continue

                current_val = float(current_metrics[key])
                z_score = self._compute_z_score(window, current_val)

                if z_score is not None and abs(z_score) > self.z_threshold:
                    # Calculate rolling stats for context
                    mean = sum(window) / len(window)
                    anomalies.append({
                        "metric": key,
                        "value": round(current_val, 2),
                        "z_score": round(z_score, 2),
                        "rolling_mean": round(mean, 2),
                        "window_size": len(window),
                        "detection_method": "z-score",
                        "severity": self._z_to_severity(abs(z_score)),
                    })

        return anomalies

    def _z_to_severity(self, z: float) -> str:
        """Map Z-score magnitude to severity level."""
        if z >= 4.0:
            return "CRITICAL"
        elif z >= 3.0:
            return "HIGH"
        elif z >= 2.5:
            return "MEDIUM"
        return "LOW"

    def get_stats(self) -> dict:
        """Return statistical info about the rolling windows."""
        stats = {}
        with self._lock:
            for key, window in self._windows.items():
                if len(window) > 0:
                    values = list(window)
                    mean = sum(values) / len(values)
                    stats[key] = {
                        "readings": len(values),
                        "mean": round(mean, 2),
                        "min": round(min(values), 2),
                        "max": round(max(values), 2),
                    }
                else:
                    stats[key] = {"readings": 0, "mean": 0, "min": 0, "max": 0}
        return stats


# ── Singleton instance ───────────────────────────────────────────────────────
_detector_instance: Optional[AnomalyDetector] = None
_detector_lock = threading.Lock()


def get_detector() -> AnomalyDetector:
    """Get or create the singleton anomaly detector."""
    global _detector_instance
    if _detector_instance is None:
        with _detector_lock:
            if _detector_instance is None:
                _detector_instance = AnomalyDetector()
    return _detector_instance
