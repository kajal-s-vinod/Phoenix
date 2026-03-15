"""
utils/offline_fallback.py
Offline Heuristic Rule Engine (Prototype mode)

As suggested by the mentor, this provides a fallback mechanism when
the internet is down or all LLM APIs are exhausted. Instead of breaking,
the system uses basic Python dictionaries (rules) to keep the pipeline 
functional during the 24-hour hackathon.
"""

def get_offline_diagnosis(anomaly_type: str, violations: list) -> dict:
    """Return a hardcoded diagnosis based on the anomaly type."""
    rules = {
        "High CPU Spike": {
            "root_cause": "A runaway process or background indexing job is consuming excessive CPU cycles.",
            "affected_components": ["Compute Node", "Task Scheduler"],
            "confidence": "HIGH",
            "impact_summary": "System responsiveness is degraded, causing potential API timeouts.",
            "technical_detail": "CPU threshold exceeded. This is an offline heuristic diagnosis."
        },
        "Memory Leak": {
            "root_cause": "An application is holding references to objects, expanding the working set memory until exhaustion.",
            "affected_components": ["Memory Manager", "Application Container"],
            "confidence": "HIGH",
            "impact_summary": "System may experience out-of-memory (OOM) kills if left unchecked.",
            "technical_detail": "Memory threshold exceeded. This is an offline heuristic diagnosis."
        },
        "High API Latency": {
            "root_cause": "Network congestion or DNS resolution delays are slowing down API responses.",
            "affected_components": ["API Gateway", "DNS Resolver"],
            "confidence": "MEDIUM",
            "impact_summary": "Users are experiencing slow load times and potential timeouts.",
            "technical_detail": "API latency threshold exceeded. This is an offline heuristic diagnosis."
        },
        "Disk I/O Saturation": {
            "root_cause": "A rogue logging process or database dump is saturating disk write speeds.",
            "affected_components": ["Storage Volume", "Logging Daemon"],
            "confidence": "HIGH",
            "impact_summary": "Database read/write operations are stalling.",
            "technical_detail": "Disk I/O threshold exceeded. This is an offline heuristic diagnosis."
        },
        "Network Degradation": {
            "root_cause": "High packet loss or adapter failure causing dropped connections.",
            "affected_components": ["Network Interface Card (NIC)", "Virtual Switch"],
            "confidence": "HIGH",
            "impact_summary": "Microservices are failing to communicate with each other.",
            "technical_detail": "Network error threshold exceeded. This is an offline heuristic diagnosis."
        }
    }

    # Default fallback if anomaly type is unknown
    fallback = {
        "root_cause": f"System metrics exceeded normal operating thresholds for {len(violations)} metric(s).",
        "affected_components": [v["metric"] for v in violations] if violations else ["System Core"],
        "confidence": "MEDIUM",
        "impact_summary": "General system degradation detected.",
        "technical_detail": "Offline heuristic diagnosis triggered due to LLM failure."
    }

    return rules.get(anomaly_type, fallback)


def get_offline_solutions(anomaly_type: str) -> dict:
    """Return hardcoded solutions based on the anomaly type."""
    rules = {
        "High CPU Spike": [
            {
                "id": 1,
                "action": "Trim Process Working Set",
                "description": "Reduce memory working set to alleviate CPU/Memory pressure.",
                "steps": ["Identify heavy process", "Send SetProcessWorkingSetSize signal", "Verify CPU drop"],
                "estimated_recovery_time_minutes": 1,
                "risk_level": "LOW",
                "effectiveness_score": 0.9,
            }
        ],
        "Memory Leak": [
            {
                "id": 1,
                "action": "Clear Temp Files (Cache)",
                "description": "Clear system temporary files to free up resources.",
                "steps": ["Scan %TEMP%", "Delete unused files", "Verify space"],
                "estimated_recovery_time_minutes": 2,
                "risk_level": "LOW",
                "effectiveness_score": 0.85,
            }
        ],
        "High API Latency": [
            {
                "id": 1,
                "action": "Flush DNS Cache",
                "description": "Clear stagnant DNS entries to improve resolution time.",
                "steps": ["Open shell", "ipconfig /flushdns", "Ping Google to verify"],
                "estimated_recovery_time_minutes": 1,
                "risk_level": "LOW",
                "effectiveness_score": 0.8,
            }
        ],
        "Disk I/O Saturation": [
            {
                "id": 1,
                "action": "Clear Temp Files (Cache)",
                "description": "Remove temp files to reduce disk pressure.",
                "steps": ["Scan %TEMP%", "Delete unused files", "Verify disk I/O drop"],
                "estimated_recovery_time_minutes": 2,
                "risk_level": "LOW",
                "effectiveness_score": 0.85,
            }
        ],
        "Network Degradation": [
            {
                "id": 1,
                "action": "Restart Network Adapter",
                "description": "Flush DNS and release/renew IP to resolve network drop.",
                "steps": ["ipconfig /release", "ipconfig /flushdns", "ipconfig /renew"],
                "estimated_recovery_time_minutes": 3,
                "risk_level": "MEDIUM",
                "effectiveness_score": 0.9,
            }
        ]
    }

    # Default fallback solutions
    fallback = [
        {
            "id": 1,
            "action": "Clear Temp Files (Cache)",
            "description": "Generic safe recovery action.",
            "steps": ["Scan and delete temp files"],
            "estimated_recovery_time_minutes": 2,
            "risk_level": "LOW",
            "effectiveness_score": 0.8,
        },
        {
            "id": 2,
            "action": "Manual Operator Intervention",
            "description": "Escalate to human operator for review.",
            "steps": ["Page on-call", "Wait for human"],
            "estimated_recovery_time_minutes": 30,
            "risk_level": "LOW",
            "effectiveness_score": 1.0,
        }
    ]

    return {"solutions": rules.get(anomaly_type, fallback)}
