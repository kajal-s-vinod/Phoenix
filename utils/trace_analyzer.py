"""
utils/trace_analyzer.py
Distributed Trace Analyzer -- Simulates distributed request traces across
a microservice architecture, detects slow/failed spans, and identifies bottlenecks.

Observability Signal #3: TRACES
"""

import time
import random
import threading
from typing import Optional

# --- Service Topology for Traces ---
# Each request flows through these services in order
_SERVICE_CHAIN = [
    {"service": "api_gateway", "name": "API Gateway", "normal_latency": (5, 30)},
    {"service": "auth_service", "name": "Auth Service", "normal_latency": (10, 50)},
    {"service": "api_server", "name": "API Server", "normal_latency": (20, 80)},
    {"service": "payment_service", "name": "Payment Service", "normal_latency": (30, 120)},
    {"service": "database", "name": "Database", "normal_latency": (5, 40)},
    {"service": "cache", "name": "Cache (Redis)", "normal_latency": (1, 10)},
]

_TRACE_ENDPOINTS = [
    "POST /api/v1/payment",
    "GET /api/v1/users/profile",
    "POST /api/v1/orders",
    "GET /api/v1/products",
    "PUT /api/v1/settings",
    "DELETE /api/v1/sessions",
]

# --- Trace buffer ---
_trace_buffer: list[dict] = []
_trace_lock = threading.Lock()
_MAX_TRACES = 50


def generate_trace(inject_bottleneck: Optional[str] = None) -> dict:
    """
    Generate a single distributed trace simulating a request path.
    
    Args:
        inject_bottleneck: Optional service name to inject a latency spike into.
    
    Returns:
        A trace dict with spans, total duration, and anomaly flags.
    """
    trace_id = f"trace-{int(time.time() * 1000) % 1000000:06d}-{random.randint(100, 999)}"
    endpoint = random.choice(_TRACE_ENDPOINTS)
    start_time = time.time()
    
    spans = []
    cumulative_offset = 0.0
    bottleneck_span = None
    has_error = False
    
    for i, svc in enumerate(_SERVICE_CHAIN):
        lo, hi = svc["normal_latency"]
        
        # Inject bottleneck if requested
        if inject_bottleneck and svc["service"] == inject_bottleneck:
            duration_ms = random.uniform(800, 3000)  # Huge spike
            status = random.choice(["slow", "error", "timeout"])
            if status == "error":
                has_error = True
        elif random.random() < 0.03:  # 3% chance of random slow span
            duration_ms = random.uniform(hi * 3, hi * 8)
            status = "slow"
        elif random.random() < 0.01:  # 1% chance of random error
            duration_ms = random.uniform(lo, hi)
            status = "error"
            has_error = True
        else:
            duration_ms = random.uniform(lo, hi)
            status = "ok"
        
        span = {
            "span_id": f"span-{i:02d}",
            "service": svc["service"],
            "service_name": svc["name"],
            "operation": endpoint,
            "start_offset_ms": round(cumulative_offset, 2),
            "duration_ms": round(duration_ms, 2),
            "status": status,
            "parent_span": f"span-{i-1:02d}" if i > 0 else None,
        }
        
        spans.append(span)
        cumulative_offset += duration_ms
        
        if status in ("slow", "error", "timeout"):
            bottleneck_span = span
    
    total_duration_ms = round(cumulative_offset, 2)
    
    # Determine if trace is anomalous (> 500ms total or has error)
    is_anomalous = total_duration_ms > 500 or has_error
    
    trace = {
        "trace_id": trace_id,
        "endpoint": endpoint,
        "timestamp": start_time,
        "total_duration_ms": total_duration_ms,
        "spans": spans,
        "span_count": len(spans),
        "has_error": has_error,
        "is_anomalous": is_anomalous,
        "bottleneck": {
            "service": bottleneck_span["service_name"],
            "duration_ms": bottleneck_span["duration_ms"],
            "status": bottleneck_span["status"],
        } if bottleneck_span else None,
    }
    
    # Add to buffer
    with _trace_lock:
        _trace_buffer.append(trace)
        while len(_trace_buffer) > _MAX_TRACES:
            _trace_buffer.pop(0)
    
    return trace


def get_recent_traces(limit: int = 20) -> list[dict]:
    """Return recent traces from buffer."""
    with _trace_lock:
        return list(_trace_buffer[-limit:])


def analyze_traces() -> dict:
    """
    Analyze recent traces to find patterns, bottlenecks, and anomalies.
    Returns a structured analysis report.
    """
    with _trace_lock:
        traces = list(_trace_buffer)
    
    if not traces:
        return {
            "total_traces": 0,
            "anomalous_traces": 0,
            "avg_latency_ms": 0,
            "p95_latency_ms": 0,
            "p99_latency_ms": 0,
            "bottleneck_services": [],
            "error_rate": 0,
            "service_latencies": {},
        }
    
    # Compute overall stats
    durations = [t["total_duration_ms"] for t in traces]
    durations_sorted = sorted(durations)
    n = len(durations_sorted)
    
    anomalous = [t for t in traces if t["is_anomalous"]]
    errors = [t for t in traces if t["has_error"]]
    
    # Per-service latency aggregation
    svc_latencies: dict[str, list[float]] = {}
    bottleneck_counts: dict[str, int] = {}
    
    for t in traces:
        for span in t["spans"]:
            svc = span["service_name"]
            if svc not in svc_latencies:
                svc_latencies[svc] = []
            svc_latencies[svc].append(span["duration_ms"])
        
        if t.get("bottleneck"):
            bn = t["bottleneck"]["service"]
            bottleneck_counts[bn] = bottleneck_counts.get(bn, 0) + 1
    
    # Compute per-service averages
    service_stats = {}
    for svc, lats in svc_latencies.items():
        avg = sum(lats) / len(lats)
        mx = max(lats)
        service_stats[svc] = {
            "avg_ms": round(avg, 2),
            "max_ms": round(mx, 2),
            "samples": len(lats),
        }
    
    # Top bottleneck services
    top_bottlenecks = sorted(bottleneck_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    
    return {
        "total_traces": len(traces),
        "anomalous_traces": len(anomalous),
        "error_count": len(errors),
        "avg_latency_ms": round(sum(durations) / len(durations), 2),
        "p95_latency_ms": round(durations_sorted[int(n * 0.95)] if n > 1 else durations_sorted[0], 2),
        "p99_latency_ms": round(durations_sorted[int(n * 0.99)] if n > 1 else durations_sorted[0], 2),
        "error_rate": round(len(errors) / len(traces) * 100, 1),
        "bottleneck_services": [{"service": s, "count": c} for s, c in top_bottlenecks],
        "service_latencies": service_stats,
    }


def get_trace_for_diagnosis() -> str:
    """Get a formatted trace summary for the Diagnosis Agent prompt."""
    analysis = analyze_traces()
    
    if analysis["total_traces"] == 0:
        return ""
    
    lines = [
        f"Distributed Trace Analysis ({analysis['total_traces']} traces):",
        f"  Avg latency: {analysis['avg_latency_ms']}ms, P95: {analysis['p95_latency_ms']}ms, P99: {analysis['p99_latency_ms']}ms",
        f"  Error rate: {analysis['error_rate']}%",
        f"  Anomalous traces: {analysis['anomalous_traces']}",
    ]
    
    if analysis["bottleneck_services"]:
        lines.append("  Top bottleneck services:")
        for bn in analysis["bottleneck_services"]:
            lines.append(f"    - {bn['service']}: {bn['count']} bottleneck events")
    
    if analysis["service_latencies"]:
        lines.append("  Per-service latency:")
        for svc, stats in analysis["service_latencies"].items():
            lines.append(f"    - {svc}: avg={stats['avg_ms']}ms, max={stats['max_ms']}ms")
    
    return "\n".join(lines)
