"""
utils/dependency_graph.py
Graph-Based Root Cause Engine -- Builds a directed dependency graph of all
infrastructure components and uses BFS/DFS traversal to find the true root cause.

This is exactly how Google SRE debugging works:
1. Build dependency graph
2. Detect anomaly in a node
3. Traverse dependencies to find the source
4. Correlate with metrics, logs, and traces
"""

import time
from collections import deque
from typing import Optional


# --- Service Dependency Graph ---
# Edges represent: source DEPENDS ON target
_DEPENDENCIES = {
    "load_balancer": {
        "name": "Load Balancer (HAProxy)",
        "type": "gateway",
        "depends_on": ["web_server_1", "web_server_2"],
    },
    "web_server_1": {
        "name": "Web Server 1 (Nginx)",
        "type": "web_server",
        "depends_on": ["api_server"],
    },
    "web_server_2": {
        "name": "Web Server 2 (Nginx)",
        "type": "web_server",
        "depends_on": ["api_server"],
    },
    "api_server": {
        "name": "API Server (FastAPI)",
        "type": "application",
        "depends_on": ["database", "cache", "worker_queue", "auth_service"],
    },
    "auth_service": {
        "name": "Auth Service",
        "type": "microservice",
        "depends_on": ["database", "cache"],
    },
    "payment_service": {
        "name": "Payment Service",
        "type": "microservice",
        "depends_on": ["database", "api_server"],
    },
    "worker_queue": {
        "name": "Worker Queue (Celery)",
        "type": "queue",
        "depends_on": ["database", "message_broker"],
    },
    "message_broker": {
        "name": "Message Broker (RabbitMQ)",
        "type": "broker",
        "depends_on": [],
    },
    "database": {
        "name": "Database (PostgreSQL)",
        "type": "database",
        "depends_on": [],
    },
    "cache": {
        "name": "Cache (Redis)",
        "type": "cache",
        "depends_on": [],
    },
}

# --- Node health states ---
_node_states: dict[str, dict] = {}


def _init_states():
    """Initialize default healthy states for all nodes."""
    global _node_states
    for node_id, node in _DEPENDENCIES.items():
        _node_states[node_id] = {
            "status": "healthy",  # healthy, degraded, critical, down
            "latency_ms": 0,
            "error_rate": 0.0,
            "last_updated": time.time(),
        }


_init_states()


def update_node_state(node_id: str, status: str = "healthy",
                      latency_ms: int = 0, error_rate: float = 0.0):
    """Update the health state of a specific node."""
    if node_id in _node_states:
        _node_states[node_id] = {
            "status": status,
            "latency_ms": latency_ms,
            "error_rate": error_rate,
            "last_updated": time.time(),
        }


def inject_failure(node_id: str, failure_type: str = "critical"):
    """Inject a failure into a specific node and propagate effects."""
    if node_id not in _DEPENDENCIES:
        return

    # Mark the failed node
    update_node_state(
        node_id,
        status="down" if failure_type == "crash" else "critical",
        latency_ms=5000 if failure_type != "crash" else 0,
        error_rate=100.0 if failure_type == "crash" else 80.0,
    )

    # Propagate failure upstream (BFS)
    # Find all nodes that depend on the failed node
    affected = _propagate_failure_upstream(node_id)
    for affected_id, severity in affected.items():
        update_node_state(
            affected_id,
            status=severity,
            latency_ms=2000 if severity == "critical" else 500,
            error_rate=60.0 if severity == "critical" else 20.0,
        )


def _propagate_failure_upstream(failed_node: str) -> dict[str, str]:
    """
    BFS upstream: find all services that depend on the failed node.
    Returns {node_id: severity} for affected upstream nodes.
    """
    affected = {}
    queue = deque([(failed_node, 0)])  # (node, distance)
    visited = {failed_node}

    while queue:
        current, dist = queue.popleft()

        # Find who depends on 'current'
        for node_id, node in _DEPENDENCIES.items():
            if current in node["depends_on"] and node_id not in visited:
                visited.add(node_id)
                severity = "critical" if dist == 0 else "degraded"
                affected[node_id] = severity
                queue.append((node_id, dist + 1))

    return affected


def find_root_cause(symptom_node: str) -> dict:
    """
    Given a node showing symptoms (high latency, errors), traverse the
    dependency graph DOWNSTREAM using DFS to find the true root cause.
    
    This is the core Google SRE debugging algorithm:
    1. Start from the symptomatic node
    2. Check each dependency
    3. If a dependency is unhealthy, recurse into it
    4. The deepest unhealthy node is the root cause
    """
    if symptom_node not in _DEPENDENCIES:
        return {"root_cause": symptom_node, "path": [symptom_node], "confidence": "LOW"}

    path = []
    root = _dfs_find_root(symptom_node, path, set())

    # Build the causal chain
    chain = []
    for node_id in path:
        node = _DEPENDENCIES.get(node_id, {})
        state = _node_states.get(node_id, {})
        chain.append({
            "node": node_id,
            "name": node.get("name", node_id),
            "type": node.get("type", "unknown"),
            "status": state.get("status", "unknown"),
            "latency_ms": state.get("latency_ms", 0),
            "error_rate": state.get("error_rate", 0),
        })

    confidence = "HIGH" if len(path) > 1 else "MEDIUM"

    return {
        "symptom_node": symptom_node,
        "root_cause_node": root,
        "root_cause_name": _DEPENDENCIES.get(root, {}).get("name", root),
        "traversal_path": chain,
        "depth": len(path),
        "confidence": confidence,
    }


def _dfs_find_root(node_id: str, path: list, visited: set) -> str:
    """DFS to find the deepest unhealthy dependency."""
    visited.add(node_id)
    path.append(node_id)

    deps = _DEPENDENCIES.get(node_id, {}).get("depends_on", [])
    deepest_unhealthy = node_id

    for dep in deps:
        if dep in visited:
            continue
        dep_state = _node_states.get(dep, {})
        dep_status = dep_state.get("status", "healthy")

        if dep_status in ("critical", "down", "degraded"):
            result = _dfs_find_root(dep, path, visited)
            deepest_unhealthy = result

    return deepest_unhealthy


def get_graph_data() -> dict:
    """Return the full dependency graph with health states for visualization."""
    nodes = []
    edges = []

    for node_id, node in _DEPENDENCIES.items():
        state = _node_states.get(node_id, {})
        nodes.append({
            "id": node_id,
            "name": node["name"],
            "type": node["type"],
            "status": state.get("status", "healthy"),
            "latency_ms": state.get("latency_ms", 0),
            "error_rate": state.get("error_rate", 0),
        })

        for dep in node["depends_on"]:
            edges.append({
                "source": node_id,
                "target": dep,
                "label": "depends_on",
            })

    # Count statuses
    healthy = sum(1 for n in nodes if n["status"] == "healthy")
    degraded = sum(1 for n in nodes if n["status"] == "degraded")
    critical = sum(1 for n in nodes if n["status"] in ("critical", "down"))

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "healthy_nodes": healthy,
        "degraded_nodes": degraded,
        "critical_nodes": critical,
    }


def reset_graph():
    """Reset all nodes to healthy state."""
    _init_states()


def get_graph_for_diagnosis() -> str:
    """Get a formatted graph summary for the Diagnosis Agent prompt."""
    data = get_graph_data()
    unhealthy = [n for n in data["nodes"] if n["status"] != "healthy"]

    if not unhealthy:
        return ""

    lines = [
        f"\nDependency Graph Analysis ({data['total_nodes']} services):",
        f"  Healthy: {data['healthy_nodes']}, Degraded: {data['degraded_nodes']}, Critical: {data['critical_nodes']}",
        "  Unhealthy services:",
    ]
    for n in unhealthy:
        lines.append(
            f"    - {n['name']} [{n['status'].upper()}]: "
            f"latency={n['latency_ms']}ms, errors={n['error_rate']}%"
        )

    # Run root cause analysis on the first critical node
    critical_nodes = [n for n in unhealthy if n["status"] in ("critical", "down")]
    if critical_nodes:
        rca = find_root_cause(critical_nodes[0]["id"])
        lines.append(f"  Graph Root Cause: {rca['root_cause_name']}")
        lines.append(f"  Traversal: {' -> '.join(n['name'] for n in rca['traversal_path'])}")

    return "\n".join(lines)
