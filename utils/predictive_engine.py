"""
utils/predictive_engine.py
Predictive Failure Detection — predicts when metrics will breach thresholds.

Uses TWO forecasting models for ensemble prediction:
  1. Linear Regression — captures steady trends
  2. EWMA (Exponential Weighted Moving Average) — weights recent data more heavily

If EITHER model predicts a breach within the horizon, a warning is raised.
"""

import math
import time
import threading
from collections import deque
from typing import Optional


class PredictiveEngine:
    """
    Predicts future metric values using dual forecasting models:
    - Linear regression for steady trends
    - EWMA for burst/acceleration detection
    """

    def __init__(self, window_size: int = 30, horizon_minutes: float = 15.0,
                 ewma_alpha: float = 0.3):
        self.window_size = window_size
        self.horizon_minutes = horizon_minutes
        self.ewma_alpha = ewma_alpha
        self._lock = threading.Lock()

        self._windows: dict[str, deque] = {
            "cpu_usage": deque(maxlen=window_size),
            "memory_usage": deque(maxlen=window_size),
            "api_latency_ms": deque(maxlen=window_size),
            "disk_io_mbps": deque(maxlen=window_size),
            "network_errors": deque(maxlen=window_size),
        }

        self._thresholds = {
            "cpu_usage": 85.0,
            "memory_usage": 88.0,
            "api_latency_ms": 5000.0,
            "disk_io_mbps": 450.0,
            "network_errors": 20,
        }

    def feed(self, metrics: dict, timestamp: Optional[float] = None):
        """Add a new metric reading with timestamp."""
        ts = timestamp or time.time()
        with self._lock:
            for key in self._windows:
                if key in metrics:
                    self._windows[key].append((ts, float(metrics[key])))

    # ── Model 1: Linear Regression ──────────────────────────────────────────

    def _linear_regression(self, points: list[tuple]) -> tuple:
        """Least-squares linear regression. Returns (slope, intercept, r_squared)."""
        n = len(points)
        if n < 5:
            return (0.0, 0.0, 0.0)

        x0 = points[0][0]
        xs = [p[0] - x0 for p in points]
        ys = [p[1] for p in points]

        sum_x = sum(xs)
        sum_y = sum(ys)
        sum_xy = sum(x * y for x, y in zip(xs, ys))
        sum_x2 = sum(x * x for x in xs)

        denom = n * sum_x2 - sum_x * sum_x
        if denom == 0:
            return (0.0, sum_y / n, 0.0)

        slope = (n * sum_xy - sum_x * sum_y) / denom
        intercept = (sum_y - slope * sum_x) / n

        # R² (coefficient of determination) — model confidence
        mean_y = sum_y / n
        ss_tot = sum((y - mean_y) ** 2 for y in ys)
        ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, ys))
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

        return (slope, intercept, max(0, r_squared))

    # ── Model 2: EWMA (Exponential Weighted Moving Average) ─────────────────

    def _ewma_forecast(self, points: list[tuple]) -> tuple:
        """
        Compute EWMA slope and forecast.
        Returns (ewma_slope_per_sec, ewma_current, confidence).
        Weights recent readings more heavily (alpha = 0.3).
        """
        if len(points) < 5:
            return (0.0, 0.0, 0.0)

        values = [p[1] for p in points]
        timestamps = [p[0] for p in points]

        # Compute EWMA of values
        ewma = values[0]
        for v in values[1:]:
            ewma = self.ewma_alpha * v + (1 - self.ewma_alpha) * ewma

        # Compute EWMA of first-differences (slope proxy)
        diffs = []
        for i in range(1, len(values)):
            dt = timestamps[i] - timestamps[i-1]
            if dt > 0:
                diffs.append((values[i] - values[i-1]) / dt)

        if not diffs:
            return (0.0, ewma, 0.0)

        ewma_slope = diffs[0]
        for d in diffs[1:]:
            ewma_slope = self.ewma_alpha * d + (1 - self.ewma_alpha) * ewma_slope

        # Confidence based on consistency of slope direction
        pos_diffs = sum(1 for d in diffs if d > 0)
        confidence = pos_diffs / len(diffs) if diffs else 0.0

        return (ewma_slope, ewma, confidence)

    # ── Main Prediction (Ensemble) ──────────────────────────────────────────

    def predict(self) -> list[dict]:
        """
        Predict threshold breaches using BOTH models.
        Returns warnings from whichever model is more confident.
        """
        predictions = []
        horizon_secs = self.horizon_minutes * 60

        with self._lock:
            for key, window in self._windows.items():
                if len(window) < 5:
                    continue

                points = list(window)
                current_val = points[-1][1]
                threshold = self._thresholds.get(key, float('inf'))

                # Skip already-breached metrics
                if current_val >= threshold:
                    continue

                remaining = threshold - current_val

                # Model 1: Linear Regression
                lr_slope, lr_intercept, lr_r2 = self._linear_regression(points)
                lr_breach_secs = (remaining / lr_slope) if lr_slope > 0 else float('inf')

                # Model 2: EWMA
                ewma_slope, ewma_val, ewma_conf = self._ewma_forecast(points)
                ewma_breach_secs = (remaining / ewma_slope) if ewma_slope > 0 else float('inf')

                # Pick the model with more urgency (lower breach time)
                # but only if it has reasonable confidence
                best_breach = float('inf')
                model_used = "none"

                if lr_slope > 0 and lr_breach_secs <= horizon_secs and lr_r2 > 0.3:
                    best_breach = lr_breach_secs
                    model_used = "linear_regression"

                if ewma_slope > 0 and ewma_breach_secs <= horizon_secs and ewma_conf > 0.4:
                    if ewma_breach_secs < best_breach:
                        best_breach = ewma_breach_secs
                        model_used = "ewma"

                if best_breach <= horizon_secs and model_used != "none":
                    slope_pm = (lr_slope if model_used == "linear_regression" else ewma_slope) * 60
                    confidence = lr_r2 if model_used == "linear_regression" else ewma_conf

                    predictions.append({
                        "metric": key,
                        "current_value": round(current_val, 2),
                        "threshold": threshold,
                        "slope_per_minute": round(slope_pm, 4),
                        "predicted_breach_minutes": round(best_breach / 60, 1),
                        "predicted_value_at_horizon": round(
                            current_val + slope_pm * self.horizon_minutes, 2
                        ),
                        "trend": "RISING",
                        "severity": self._time_to_severity(best_breach / 60),
                        "model": model_used,
                        "model_confidence": round(confidence, 3),
                        "message": (
                            f"{key} trending upward at {abs(slope_pm):.2f}/min "
                            f"(model: {model_used}, confidence: {confidence:.1%}). "
                            f"Predicted breach in ~{best_breach/60:.1f} min."
                        ),
                    })

        predictions.sort(key=lambda p: p["predicted_breach_minutes"])
        return predictions

    def _time_to_severity(self, minutes: float) -> str:
        if minutes <= 3:
            return "CRITICAL"
        elif minutes <= 7:
            return "HIGH"
        elif minutes <= 12:
            return "MEDIUM"
        return "LOW"

    def get_trends(self) -> dict:
        """Get current trend analysis with model details."""
        trends = {}
        with self._lock:
            for key, window in self._windows.items():
                if len(window) < 3:
                    trends[key] = {"trend": "INSUFFICIENT_DATA", "readings": len(window)}
                    continue

                points = list(window)
                lr_slope, _, lr_r2 = self._linear_regression(points)
                ewma_slope, ewma_val, ewma_conf = self._ewma_forecast(points)
                slope_per_min = lr_slope * 60

                if abs(slope_per_min) < 0.1:
                    direction = "STABLE"
                elif slope_per_min > 0:
                    direction = "RISING"
                else:
                    direction = "FALLING"

                trends[key] = {
                    "trend": direction,
                    "slope_per_minute": round(slope_per_min, 4),
                    "current": round(points[-1][1], 2),
                    "readings": len(points),
                    "lr_r_squared": round(lr_r2, 3),
                    "ewma_value": round(ewma_val, 2),
                    "ewma_confidence": round(ewma_conf, 3),
                }
        return trends


# ── Singleton ────────────────────────────────────────────────────────────────
_engine: Optional[PredictiveEngine] = None
_engine_lock = threading.Lock()


def get_predictive_engine() -> PredictiveEngine:
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = PredictiveEngine()
    return _engine

