"""
utils/process_inspector.py
Process-Level AI Investigation — collects top CPU/Memory processes.

Uses psutil to inspect running processes and identify resource hogs,
zombie processes, and thread counts. This gives PHOENIX process-level
intelligence for precise diagnosis and targeted healing.
"""

import psutil
import time
from typing import Optional


def get_top_processes(sort_by: str = "cpu", limit: int = 5) -> list[dict]:
    """
    Get the top processes sorted by CPU or memory usage.
    Returns a list of process info dicts.
    """
    processes = []

    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent',
                                      'num_threads', 'status', 'create_time']):
        try:
            info = proc.info
            if info['cpu_percent'] is None:
                info['cpu_percent'] = 0.0
            if info['memory_percent'] is None:
                info['memory_percent'] = 0.0
            processes.append({
                "pid": info['pid'],
                "name": info['name'] or "Unknown",
                "cpu_percent": round(info['cpu_percent'], 1),
                "memory_percent": round(info['memory_percent'], 1),
                "threads": info['num_threads'] or 0,
                "status": info['status'] or "unknown",
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    # Sort by the requested field
    sort_key = "cpu_percent" if sort_by == "cpu" else "memory_percent"
    processes.sort(key=lambda p: p[sort_key], reverse=True)

    return processes[:limit]


def get_process_summary() -> dict:
    """
    Get a comprehensive process-level summary of the system.
    Identifies resource hogs, zombie processes, and system load.
    """
    total_processes = 0
    zombie_count = 0
    total_threads = 0
    high_cpu_processes = []  # > 50% CPU
    high_mem_processes = []  # > 10% memory

    # First call to initialize CPU tracking
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
        pass
    time.sleep(0.1)

    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent',
                                      'num_threads', 'status']):
        try:
            info = proc.info
            total_processes += 1
            total_threads += info.get('num_threads', 0) or 0

            if info.get('status') == 'zombie':
                zombie_count += 1

            cpu = info.get('cpu_percent', 0) or 0
            mem = info.get('memory_percent', 0) or 0

            if cpu > 50:
                high_cpu_processes.append({
                    "pid": info['pid'],
                    "name": info['name'] or "Unknown",
                    "cpu_percent": round(cpu, 1),
                })

            if mem > 10:
                high_mem_processes.append({
                    "pid": info['pid'],
                    "name": info['name'] or "Unknown",
                    "memory_percent": round(mem, 1),
                })

        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    top_cpu = get_top_processes("cpu", 3)
    top_mem = get_top_processes("memory", 3)

    return {
        "total_processes": total_processes,
        "total_threads": total_threads,
        "zombie_processes": zombie_count,
        "high_cpu_processes": high_cpu_processes,
        "high_memory_processes": high_mem_processes,
        "top_cpu": top_cpu,
        "top_memory": top_mem,
        "timestamp": time.time(),
    }


def get_process_for_diagnosis() -> str:
    """
    Generate a text summary of process-level data to inject into
    the LLM prompt for more precise diagnosis.
    """
    summary = get_process_summary()
    lines = []
    lines.append(f"Total processes: {summary['total_processes']}, "
                 f"Total threads: {summary['total_threads']}, "
                 f"Zombies: {summary['zombie_processes']}")

    if summary['top_cpu']:
        cpu_lines = [f"  - {p['name']} (PID {p['pid']}): {p['cpu_percent']}% CPU"
                     for p in summary['top_cpu']]
        lines.append("Top CPU consumers:\n" + "\n".join(cpu_lines))

    if summary['top_memory']:
        mem_lines = [f"  - {p['name']} (PID {p['pid']}): {p['memory_percent']}% MEM"
                     for p in summary['top_memory']]
        lines.append("Top Memory consumers:\n" + "\n".join(mem_lines))

    return "\n".join(lines)
