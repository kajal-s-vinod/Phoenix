"""
utils/infra_map.py
Infrastructure Map — simulated multi-node infrastructure with health tracking.

Creates a virtual infrastructure of servers, load balancers, and databases
with real-time health status. Even though the nodes are simulated for the
hackathon, PHOENIX monitors them as if they were real machines.
"""

import time
import random
from typing import Optional


# ── Simulated Infrastructure Topology ────────────────────────────────────────

INFRASTRUCTURE = {
    "load_balancer": {
        "id": "LB-01",
        "name": "Load Balancer (HAProxy)",
        "type": "load_balancer",
        "ip": "10.0.0.1",
        "children": ["web-01", "web-02"],
    },
    "web-01": {
        "id": "WEB-01",
        "name": "Web Server 1 (Nginx)",
        "type": "web_server",
        "ip": "10.0.1.1",
        "children": ["api-01"],
    },
    "web-02": {
        "id": "WEB-02",
        "name": "Web Server 2 (Nginx)",
        "type": "web_server",
        "ip": "10.0.1.2",
        "children": ["api-01"],
    },
    "api-01": {
        "id": "API-01",
        "name": "API Server (FastAPI)",
        "type": "api_server",
        "ip": "10.0.2.1",
        "children": ["db-01", "cache-01"],
    },
    "db-01": {
        "id": "DB-01",
        "name": "Database (PostgreSQL)",
        "type": "database",
        "ip": "10.0.3.1",
        "children": [],
    },
    "cache-01": {
        "id": "CACHE-01",
        "name": "Cache (Redis)",
        "type": "cache",
        "ip": "10.0.3.2",
        "children": [],
    },
}

# Track which node is currently affected
_affected_node: Optional[str] = None
_node_health: dict[str, dict] = {}


def _init_health():
    """Initialize all nodes as healthy."""
    global _node_health
    for key, node in INFRASTRUCTURE.items():
        _node_health[key] = {
            "status": "healthy",
            "cpu": round(random.uniform(15, 45), 1),
            "memory": round(random.uniform(30, 60), 1),
            "uptime_hours": round(random.uniform(24, 720), 1),
            "last_check": time.time(),
        }


# Initialize on module load
_init_health()


def update_node_health(anomaly_type: Optional[str] = None, severity: str = "NONE"):
    """
    Update node health based on the current anomaly.
    Maps anomaly types to affected infrastructure nodes.
    """
    global _affected_node, _node_health

    # Reset all to healthy first
    for key in _node_health:
        _node_health[key]["status"] = "healthy"
        _node_health[key]["cpu"] = round(random.uniform(15, 45), 1)
        _node_health[key]["memory"] = round(random.uniform(30, 60), 1)
        _node_health[key]["last_check"] = time.time()

    if anomaly_type is None or severity == "NONE":
        _affected_node = None
        return

    # Map anomaly types to affected nodes
    anomaly_node_map = {
        "CPU Spike": "api-01",
        "Memory Leak": "web-01",
        "High API Latency": "api-01",
        "Disk I/O Saturation": "db-01",
        "Network Degradation": "load_balancer",
        "Cascading Failure": "api-01",
    }

    affected = anomaly_node_map.get(anomaly_type, "api-01")
    _affected_node = affected

    # Mark the affected node
    status = "critical" if severity in ("CRITICAL", "HIGH") else "warning"
    _node_health[affected]["status"] = status
    _node_health[affected]["cpu"] = round(random.uniform(85, 99), 1) if "CPU" in (anomaly_type or "") else _node_health[affected]["cpu"]
    _node_health[affected]["memory"] = round(random.uniform(90, 99), 1) if "Memory" in (anomaly_type or "") else _node_health[affected]["memory"]

    # If cascading, affect children too
    if anomaly_type == "Cascading Failure":
        children = INFRASTRUCTURE[affected].get("children", [])
        for child in children:
            if child in _node_health:
                _node_health[child]["status"] = "warning"
                _node_health[child]["cpu"] = round(random.uniform(70, 85), 1)


def get_infra_map() -> dict:
    """Return the full infrastructure map with health status."""
    nodes = []
    for key, node in INFRASTRUCTURE.items():
        health = _node_health.get(key, {})
        nodes.append({
            **node,
            "key": key,
            "status": health.get("status", "healthy"),
            "cpu": health.get("cpu", 0),
            "memory": health.get("memory", 0),
            "uptime_hours": health.get("uptime_hours", 0),
            "is_affected": key == _affected_node,
        })

    return {
        "nodes": nodes,
        "affected_node": _affected_node,
        "total_nodes": len(nodes),
        "healthy_nodes": sum(1 for n in nodes if n["status"] == "healthy"),
        "warning_nodes": sum(1 for n in nodes if n["status"] == "warning"),
        "critical_nodes": sum(1 for n in nodes if n["status"] == "critical"),
        "topology": {
            "load_balancer": ["web-01", "web-02"],
            "web-01": ["api-01"],
            "web-02": ["api-01"],
            "api-01": ["db-01", "cache-01"],
        },
    }
