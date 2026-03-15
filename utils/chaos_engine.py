"""
utils/chaos_engine.py
Chaos Engineering Mode -- Netflix Chaos Monkey inspired.
Intentionally injects failures into the system and validates that
PHOENIX can detect and heal them autonomously.

This proves PHOENIX's resilience in a live demo.
"""

import time
import random
import multiprocessing
import threading
from typing import Optional


# --- Chaos experiment results ---
_chaos_history: list[dict] = []
_chaos_lock = threading.Lock()
_active_chaos: Optional[dict] = None


# --- Chaos failure types ---
CHAOS_TYPES = {
    "cpu_spike": {
        "name": "CPU Spike",
        "description": "Spawns CPU-burning processes to max out cores",
        "severity": "HIGH",
        "netflix_equivalent": "Chaos Monkey (compute stress)",
    },
    "memory_leak": {
        "name": "Memory Leak",
        "description": "Gradually allocates memory to simulate a leak",
        "severity": "HIGH",
        "netflix_equivalent": "Chaos Kong (resource exhaustion)",
    },
    "service_crash": {
        "name": "Service Crash",
        "description": "Simulates a microservice going down",
        "severity": "CRITICAL",
        "netflix_equivalent": "Chaos Monkey (instance termination)",
    },
    "network_latency": {
        "name": "Network Latency Injection",
        "description": "Injects high latency into service calls",
        "severity": "MEDIUM",
        "netflix_equivalent": "Latency Monkey",
    },
    "dependency_failure": {
        "name": "Dependency Failure",
        "description": "Takes down a critical dependency (DB/Cache)",
        "severity": "CRITICAL",
        "netflix_equivalent": "Chaos Kong (dependency kill)",
    },
}


def _burn_cpu():
    """Infinite loop to consume CPU."""
    while True:
        _ = 2 ** 10000


def run_chaos_experiment(chaos_type: str, duration_seconds: int = 30) -> dict:
    """
    Run a chaos engineering experiment.
    
    Args:
        chaos_type: One of CHAOS_TYPES keys
        duration_seconds: How long to run the chaos (default 30s)
    
    Returns:
        Experiment result dict
    """
    global _active_chaos

    if chaos_type not in CHAOS_TYPES:
        return {"error": f"Unknown chaos type: {chaos_type}", "available": list(CHAOS_TYPES.keys())}

    chaos_info = CHAOS_TYPES[chaos_type]
    experiment_id = f"CHAOS-{int(time.time()) % 100000}"

    _active_chaos = {
        "experiment_id": experiment_id,
        "type": chaos_type,
        "name": chaos_info["name"],
        "started_at": time.time(),
        "duration_seconds": duration_seconds,
        "status": "RUNNING",
    }

    result = {
        "experiment_id": experiment_id,
        "type": chaos_type,
        "name": chaos_info["name"],
        "description": chaos_info["description"],
        "severity": chaos_info["severity"],
        "netflix_equivalent": chaos_info["netflix_equivalent"],
        "started_at": time.time(),
        "duration_seconds": duration_seconds,
        "status": "COMPLETED",
        "injection_details": {},
    }

    try:
        if chaos_type == "cpu_spike":
            result["injection_details"] = _inject_cpu_spike(duration_seconds)

        elif chaos_type == "memory_leak":
            result["injection_details"] = _inject_memory_leak(duration_seconds)

        elif chaos_type == "service_crash":
            result["injection_details"] = _inject_service_crash()

        elif chaos_type == "network_latency":
            result["injection_details"] = _inject_network_latency()

        elif chaos_type == "dependency_failure":
            result["injection_details"] = _inject_dependency_failure()

    except Exception as e:
        result["status"] = "ERROR"
        result["error"] = str(e)

    result["completed_at"] = time.time()
    result["elapsed_seconds"] = round(result["completed_at"] - result["started_at"], 2)

    # Save to history
    with _chaos_lock:
        _chaos_history.append(result)
    _active_chaos = None

    return result


def _inject_cpu_spike(duration: int) -> dict:
    """Spawn CPU-burning processes for the specified duration."""
    import os
    cores = max(1, os.cpu_count() // 2) if os.cpu_count() else 2
    processes = []

    for _ in range(cores):
        p = multiprocessing.Process(target=_burn_cpu, daemon=True)
        p.start()
        processes.append(p)

    # Let them burn for the duration, then kill
    time.sleep(min(duration, 15))  # Cap at 15s for safety

    for p in processes:
        p.terminate()
        p.join(timeout=2)

    return {
        "cores_burned": cores,
        "duration_actual": min(duration, 15),
        "processes_spawned": len(processes),
        "processes_terminated": sum(1 for p in processes if not p.is_alive()),
    }


def _inject_memory_leak(duration: int) -> dict:
    """Allocate memory gradually to simulate a leak."""
    leaked = []
    total_mb = 0
    target = min(200, duration * 10)  # Cap at 200MB

    try:
        while total_mb < target:
            chunk = "X" * (1024 * 1024 * 5)  # 5MB chunks
            leaked.append(chunk)
            total_mb += 5
            time.sleep(0.5)
    except MemoryError:
        pass

    # Release
    del leaked

    return {
        "memory_allocated_mb": total_mb,
        "memory_released": True,
    }


def _inject_service_crash() -> dict:
    """Simulate a service crash by updating the dependency graph."""
    try:
        from utils.dependency_graph import inject_failure
        service = random.choice(["api_server", "payment_service", "auth_service"])
        inject_failure(service, "crash")
        return {
            "service_crashed": service,
            "propagation": "upstream dependencies affected",
        }
    except Exception as e:
        return {"error": str(e)}


def _inject_network_latency() -> dict:
    """Simulate network latency by injecting slow traces."""
    try:
        from utils.trace_analyzer import generate_trace
        slow_traces = []
        for _ in range(5):
            t = generate_trace(inject_bottleneck="api_server")
            slow_traces.append(t["trace_id"])
        return {
            "traces_injected": len(slow_traces),
            "bottleneck_service": "api_server",
            "trace_ids": slow_traces,
        }
    except Exception as e:
        return {"error": str(e)}


def _inject_dependency_failure() -> dict:
    """Simulate a critical dependency going down."""
    try:
        from utils.dependency_graph import inject_failure
        dep = random.choice(["database", "cache", "message_broker"])
        inject_failure(dep, "crash")

        from utils.log_analyzer import generate_log_batch
        scenario_map = {
            "database": "db_connection_leak",
            "cache": "redis_oom",
            "message_broker": "disk_full",
        }
        generate_log_batch(inject_scenario=scenario_map.get(dep, "db_connection_leak"))

        return {
            "dependency_killed": dep,
            "log_scenario_injected": scenario_map.get(dep),
            "cascade_propagated": True,
        }
    except Exception as e:
        return {"error": str(e)}


def get_chaos_history() -> list[dict]:
    """Return history of all chaos experiments."""
    with _chaos_lock:
        return list(_chaos_history)


def get_active_chaos() -> Optional[dict]:
    """Return the currently active chaos experiment, if any."""
    return _active_chaos


def get_available_chaos_types() -> list[dict]:
    """Return the list of available chaos experiment types."""
    return [
        {
            "id": k,
            "name": v["name"],
            "description": v["description"],
            "severity": v["severity"],
            "netflix_equivalent": v["netflix_equivalent"],
        }
        for k, v in CHAOS_TYPES.items()
    ]
