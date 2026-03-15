"""
utils/log_analyzer.py
Log Intelligence Engine -- Simulates realistic log streams from distributed
infrastructure nodes, clusters errors, and uses LLM to extract root causes.

Observability Signal #2: LOGS
"""

import time
import random
import threading
from collections import defaultdict
from typing import Optional


# --- Simulated Log Templates per Service ---
_LOG_TEMPLATES = {
    "load_balancer": {
        "INFO": [
            "Upstream server 10.0.1.{n} selected, weight=1",
            "Health check passed for backend web-0{n}",
            "Connection from client {ip} accepted",
            "Request routed to backend pool 'web-servers'",
        ],
        "WARN": [
            "Backend web-0{n} response time {ms}ms exceeds threshold (500ms)",
            "Connection pool 80% utilized ({count}/500 connections)",
            "Retry attempt {n} for upstream 10.0.1.1",
        ],
        "ERROR": [
            "Backend web-01 health check FAILED: connection refused",
            "502 Bad Gateway: all upstream servers unreachable",
            "Connection timeout to backend after 30000ms",
            "Max retries exceeded for upstream pool 'web-servers'",
        ],
        "FATAL": [
            "CRITICAL: No healthy backends available. Circuit breaker OPEN.",
        ],
    },
    "api_server": {
        "INFO": [
            "POST /api/v1/payment processed in {ms}ms",
            "GET /api/v1/users returned 200 ({ms}ms)",
            "Database connection pool: {count}/50 active",
            "Cache HIT for key user:{n} (latency: {ms}ms)",
        ],
        "WARN": [
            "Slow query detected: SELECT * FROM orders took {ms}ms",
            "Database connection pool 85% utilized ({count}/50)",
            "Redis connection timeout, retrying (attempt {n}/3)",
            "Memory usage at {pct}% -- approaching limit",
        ],
        "ERROR": [
            "Database connection pool EXHAUSTED: 50/50 connections in use",
            "Redis ETIMEDOUT: connection to cache-01:6379 failed",
            "Unhandled exception in /api/v1/payment: NullPointerException",
            "OOM Kill risk: process using {pct}% of available memory",
            "Deadlock detected in transaction handler thread-{n}",
        ],
        "FATAL": [
            "FATAL: Cannot allocate memory. Service shutting down.",
            "FATAL: Database connection pool exhausted. All requests failing.",
        ],
    },
    "database": {
        "INFO": [
            "Checkpoint completed: {count} buffers written",
            "Autovacuum running on table 'orders'",
            "Replication lag: {ms}ms (within threshold)",
            "Connection accepted from 10.0.2.1:{port}",
        ],
        "WARN": [
            "Slow query: SELECT * FROM transactions WHERE... ({ms}ms)",
            "Lock wait timeout exceeded for table 'payments'",
            "Replication lag increased to {ms}ms",
            "Disk usage at {pct}% on /var/lib/postgresql/data",
        ],
        "ERROR": [
            "Connection limit reached: 100/100 connections",
            "Lock deadlock detected between transactions {n} and {n2}",
            "WAL segment overflow: disk space critically low",
            "Replication BROKEN: standby fell behind by {count} segments",
        ],
        "FATAL": [
            "FATAL: too many connections for role 'app_user'",
            "FATAL: could not write to WAL: No space left on device",
        ],
    },
    "cache": {
        "INFO": [
            "SET key session:{n} (TTL: 3600s)",
            "GET key user:{n} -- HIT (latency: {ms}ms)",
            "Memory usage: {pct}%, eviction policy: allkeys-lru",
            "Connected clients: {count}",
        ],
        "WARN": [
            "Memory usage at {pct}% -- eviction starting",
            "Slow command detected: KEYS * took {ms}ms",
            "Client connection from 10.0.2.1 closed (timeout)",
        ],
        "ERROR": [
            "OOM: command not allowed when used memory > maxmemory",
            "Connection refused: max clients reached ({count}/10000)",
            "RDB snapshot FAILED: disk write error",
            "Eviction loop: {count} keys evicted in last 10s",
        ],
        "FATAL": [
            "FATAL: Redis out of memory. Cannot accept writes.",
        ],
    },
    "worker_queue": {
        "INFO": [
            "Job {n} processed successfully ({ms}ms)",
            "Queue depth: {count} pending jobs",
            "Worker thread {n} idle, waiting for jobs",
        ],
        "WARN": [
            "Queue depth exceeded 1000: {count} pending jobs",
            "Job {n} processing time {ms}ms exceeds SLA (500ms)",
            "Worker thread {n} unresponsive for 30s, restarting",
        ],
        "ERROR": [
            "Job {n} FAILED after 3 retries: connection to DB refused",
            "Dead letter queue growing: {count} failed jobs",
            "Queue consumer disconnected: broker unreachable",
        ],
        "FATAL": [
            "FATAL: Message broker connection lost. All workers stopped.",
        ],
    },
}

# --- Simulated failure scenarios (realistic cascading failure logs) ---
_FAILURE_SCENARIOS = {
    "db_connection_leak": {
        "database": ["ERROR", "Connection limit reached: 100/100 connections"],
        "api_server": ["ERROR", "Database connection pool EXHAUSTED: 50/50 connections in use"],
        "load_balancer": ["ERROR", "502 Bad Gateway: all upstream servers unreachable"],
    },
    "redis_oom": {
        "cache": ["FATAL", "FATAL: Redis out of memory. Cannot accept writes."],
        "api_server": ["ERROR", "Redis ETIMEDOUT: connection to cache-01:6379 failed"],
        "api_server_2": ["WARN", "Memory usage at 92% -- approaching limit"],
    },
    "disk_full": {
        "database": ["FATAL", "FATAL: could not write to WAL: No space left on device"],
        "api_server": ["ERROR", "Unhandled exception in /api/v1/payment: NullPointerException"],
        "worker_queue": ["ERROR", "Job 5823 FAILED after 3 retries: connection to DB refused"],
    },
    "memory_leak": {
        "api_server": ["FATAL", "FATAL: Cannot allocate memory. Service shutting down."],
        "load_balancer": ["ERROR", "Backend web-01 health check FAILED: connection refused"],
        "worker_queue": ["WARN", "Queue depth exceeded 1000: 2847 pending jobs"],
    },
    "cpu_spike": {
        "api_server": ["ERROR", "Deadlock detected in transaction handler thread-4"],
        "api_server_2": ["WARN", "Slow query detected: SELECT * FROM orders took 4500ms"],
        "database": ["WARN", "Lock wait timeout exceeded for table 'payments'"],
    },
}

# --- Log buffer ---
_log_buffer: list[dict] = []
_log_lock = threading.Lock()
_MAX_BUFFER = 200
_active_scenario: Optional[str] = None


def _fill_template(template: str) -> str:
    """Fill in random values for log template placeholders."""
    return template.format(
        n=random.randint(1, 9),
        n2=random.randint(10, 99),
        ip=f"192.168.{random.randint(1, 254)}.{random.randint(1, 254)}",
        ms=random.randint(1, 5000),
        count=random.randint(10, 5000),
        pct=random.randint(60, 99),
        port=random.randint(30000, 65000),
    )


def generate_log_batch(inject_scenario: Optional[str] = None) -> list[dict]:
    """
    Generate a batch of realistic logs from the distributed infrastructure.
    If inject_scenario is provided, generate failure-specific logs.
    """
    global _active_scenario
    logs = []
    ts = time.time()

    if inject_scenario and inject_scenario in _FAILURE_SCENARIOS:
        _active_scenario = inject_scenario
        scenario = _FAILURE_SCENARIOS[inject_scenario]
        for svc_key, (level, msg) in scenario.items():
            svc = svc_key.replace("_2", "")
            logs.append({
                "timestamp": ts + random.uniform(0, 2),
                "service": svc,
                "level": level,
                "message": msg,
                "scenario": inject_scenario,
            })
    else:
        _active_scenario = None

    # Always also generate some normal background logs
    services = list(_LOG_TEMPLATES.keys())
    for _ in range(random.randint(5, 12)):
        svc = random.choice(services)
        # Weighted level selection: mostly INFO, rarely ERROR
        level = random.choices(
            ["INFO", "WARN", "ERROR", "FATAL"],
            weights=[70, 20, 8, 2],
            k=1,
        )[0]
        templates = _LOG_TEMPLATES[svc].get(level, [])
        if templates:
            msg = _fill_template(random.choice(templates))
            logs.append({
                "timestamp": ts + random.uniform(0, 5),
                "service": svc,
                "level": level,
                "message": msg,
                "scenario": None,
            })

    # Add to buffer
    with _log_lock:
        _log_buffer.extend(logs)
        # Trim buffer
        while len(_log_buffer) > _MAX_BUFFER:
            _log_buffer.pop(0)

    return logs


def get_recent_logs(limit: int = 50) -> list[dict]:
    """Return the most recent logs from the buffer."""
    with _log_lock:
        return list(_log_buffer[-limit:])


def get_error_summary() -> dict:
    """Cluster and summarize error/fatal logs by service."""
    with _log_lock:
        errors = [l for l in _log_buffer if l["level"] in ("ERROR", "FATAL")]

    clusters: dict[str, list[str]] = defaultdict(list)
    for e in errors:
        clusters[e["service"]].append(e["message"])

    summary = {}
    for svc, msgs in clusters.items():
        # Count unique messages
        msg_counts: dict[str, int] = defaultdict(int)
        for m in msgs:
            msg_counts[m] += 1
        top_errors = sorted(msg_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        summary[svc] = {
            "total_errors": len(msgs),
            "top_errors": [{"message": m, "count": c} for m, c in top_errors],
        }

    return {
        "total_errors": len(errors),
        "services_affected": list(clusters.keys()),
        "clusters": summary,
        "active_scenario": _active_scenario,
    }


def analyze_logs_with_llm() -> dict:
    """Use the LLM router to analyze clustered error logs for root cause."""
    error_sum = get_error_summary()

    if error_sum["total_errors"] == 0:
        return {
            "analysis": "No errors detected in recent logs. All services operating normally.",
            "root_cause_hints": [],
            "provider": "N/A",
        }

    # Build a prompt for the LLM
    error_lines = []
    for svc, data in error_sum["clusters"].items():
        error_lines.append(f"\n[{svc.upper()}] ({data['total_errors']} errors)")
        for e in data["top_errors"]:
            error_lines.append(f"  - [{e['count']}x] {e['message']}")

    prompt = (
        "Analyze these distributed infrastructure error logs and identify the root cause:\n"
        + "\n".join(error_lines)
        + "\n\nProvide: 1) The most likely root cause 2) The affected service chain "
        "3) Recommended immediate action. Be concise (3-4 sentences)."
    )

    try:
        from utils.llm_router import get_router
        router = get_router()
        analysis = router.call_llm(
            system_prompt="You are an expert SRE analyzing distributed system logs. Be concise and actionable.",
            user_prompt=prompt,
            max_tokens=300,
            temperature=0.3,
        )
        provider = "LLM"
    except Exception:
        # Offline fallback
        analysis = _offline_log_analysis(error_sum)
        provider = "Offline Heuristic"

    return {
        "analysis": analysis,
        "error_summary": error_sum,
        "root_cause_hints": error_sum["services_affected"],
        "provider": provider,
    }


def _offline_log_analysis(error_sum: dict) -> str:
    """Simple offline log analysis when LLM is unavailable."""
    services = error_sum.get("services_affected", [])
    if "database" in services and "api_server" in services:
        return "Root cause: Database connection exhaustion cascading to API layer. Recommended: Restart DB connection pool and check for connection leaks."
    elif "cache" in services:
        return "Root cause: Cache (Redis) failure causing API timeouts. Recommended: Clear Redis memory or restart cache service."
    elif "api_server" in services:
        return "Root cause: API server resource exhaustion. Recommended: Scale API instances or restart affected service."
    elif "load_balancer" in services:
        return "Root cause: Load balancer cannot reach backends. Recommended: Check backend health and network connectivity."
    return "Root cause: Multiple service errors detected. Recommended: Check service dependencies and recent deployments."
