"""
utils/webhook_notifier.py
Discord / Slack webhook integration for PHOENIX alerting.
Sends rich formatted messages when anomalies are detected.
"""

import os
import json
import threading
import time
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()

DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")


def _severity_color(severity: str) -> int:
    """Return a Discord embed color based on severity."""
    return {
        "CRITICAL": 0xE63946,  # Red
        "HIGH": 0xF4A261,      # Orange
        "MEDIUM": 0xFFCC55,    # Yellow
        "LOW": 0x2A9D8F,       # Teal
    }.get(severity, 0x6A85C0)


def send_discord_alert(report: dict):
    """Send a rich embed message to a Discord webhook."""
    if not DISCORD_WEBHOOK_URL:
        return

    try:
        monitoring = report.get("monitoring_report", {})
        diagnosis = report.get("diagnosis") or {}
        decision = report.get("decision") or {}
        healing = report.get("healing") or {}
        metrics = report.get("metrics", {})

        severity = monitoring.get("overall_severity", "UNKNOWN")
        anomaly_type = monitoring.get("anomaly_type", "Unknown Anomaly")
        healing_status = healing.get("status", "N/A")

        # Build fields
        fields = []

        # Severity & type
        fields.append({
            "name": "🚨 Anomaly Type",
            "value": f"**{anomaly_type}** — Severity: **{severity}**",
            "inline": False,
        })

        # Key metrics
        metric_lines = []
        for key in ["cpu_usage", "memory_usage", "api_latency_ms", "disk_io_mbps", "network_errors"]:
            val = metrics.get(key, "N/A")
            metric_lines.append(f"`{key}`: **{val}**")
        fields.append({
            "name": "📊 Metrics Snapshot",
            "value": " | ".join(metric_lines),
            "inline": False,
        })

        # Root cause
        if diagnosis.get("root_cause"):
            fields.append({
                "name": "🧠 Root Cause Analysis",
                "value": diagnosis["root_cause"][:500],
                "inline": False,
            })

        # Proposed solution
        selected = decision.get("selected_solution", {})
        if selected.get("action"):
            fields.append({
                "name": "💡 Proposed Solution",
                "value": f"**{selected['action']}**\nRisk: {selected.get('risk_level', 'N/A')} | ETA: {selected.get('estimated_recovery_time_minutes', 'N/A')} min",
                "inline": False,
            })

        # Healing status
        status_emoji = {
            "RECOVERED": "✅",
            "PARTIAL_RECOVERY": "⚠️",
            "AWAITING_APPROVAL": "⏳",
            "FAILED": "❌",
        }.get(healing_status, "🔄")

        fields.append({
            "name": "🔧 Healing Status",
            "value": f"{status_emoji} **{healing_status}**",
            "inline": True,
        })

        # Real action result
        real_action = healing.get("real_action_result", {})
        if real_action.get("action"):
            fields.append({
                "name": "⚡ Real Action Executed",
                "value": f"`{real_action['action']}` — {'✅ Success' if real_action.get('success') else '❌ Failed'}\n{real_action.get('details', '')[:200]}",
                "inline": False,
            })

        # HITL notice
        if healing_status == "AWAITING_APPROVAL":
            incident_id = healing.get("incident_id", "N/A")
            fields.append({
                "name": "🔐 Human Approval Required",
                "value": f"Incident **{incident_id}** requires manual approval.\nUse the dashboard or `POST /monitor/approve/{incident_id}` to approve.",
                "inline": False,
            })

        # Build embed
        embed = {
            "title": f"🔥 PHOENIX Alert — {anomaly_type}",
            "description": f"Self-Healing Infrastructure AI detected an incident.",
            "color": _severity_color(severity),
            "fields": fields,
            "footer": {
                "text": f"PHOENIX v3.0 • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            },
            "timestamp": datetime.utcnow().isoformat(),
        }

        payload = {
            "username": "PHOENIX AI",
            "avatar_url": "https://em-content.zobj.net/source/twitter/376/fire_1f525.png",
            "embeds": [embed],
        }

        response = requests.post(
            DISCORD_WEBHOOK_URL,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        print(f"[PHOENIX] 📨 Discord alert sent successfully.")

    except Exception as e:
        print(f"[PHOENIX] ⚠️ Discord webhook failed: {e}")


def send_slack_alert(report: dict):
    """Send a formatted Block Kit message to a Slack webhook."""
    if not SLACK_WEBHOOK_URL:
        return

    try:
        monitoring = report.get("monitoring_report", {})
        diagnosis = report.get("diagnosis") or {}
        decision = report.get("decision") or {}
        healing = report.get("healing") or {}
        metrics = report.get("metrics", {})

        severity = monitoring.get("overall_severity", "UNKNOWN")
        anomaly_type = monitoring.get("anomaly_type", "Unknown Anomaly")
        healing_status = healing.get("status", "N/A")

        status_emoji = {
            "RECOVERED": "✅",
            "PARTIAL_RECOVERY": "⚠️",
            "AWAITING_APPROVAL": "⏳",
            "FAILED": "❌",
        }.get(healing_status, "🔄")

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔥 PHOENIX Alert — {anomaly_type}",
                    "emoji": True,
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Severity:*\n{severity}"},
                    {"type": "mrkdwn", "text": f"*Status:*\n{status_emoji} {healing_status}"},
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*📊 Metrics:*\n"
                        f"CPU: `{metrics.get('cpu_usage', 'N/A')}%` | "
                        f"Memory: `{metrics.get('memory_usage', 'N/A')}%` | "
                        f"Latency: `{metrics.get('api_latency_ms', 'N/A')}ms`"
                    ),
                }
            },
        ]

        # Root cause
        if diagnosis.get("root_cause"):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*🧠 Root Cause:*\n{diagnosis['root_cause'][:500]}",
                }
            })

        # Selected solution
        selected = decision.get("selected_solution", {})
        if selected.get("action"):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*💡 Solution:* {selected['action']} (Risk: {selected.get('risk_level', 'N/A')}, ETA: {selected.get('estimated_recovery_time_minutes', 'N/A')} min)",
                }
            })

        # HITL notice
        if healing_status == "AWAITING_APPROVAL":
            incident_id = healing.get("incident_id", "N/A")
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🔐 *Human Approval Required* — Incident `{incident_id}` needs manual approval before healing can proceed.",
                }
            })

        blocks.append({"type": "divider"})
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"PHOENIX v3.0 • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                }
            ]
        })

        payload = {"blocks": blocks}

        response = requests.post(
            SLACK_WEBHOOK_URL,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        print(f"[PHOENIX] 📨 Slack alert sent successfully.")

    except Exception as e:
        print(f"[PHOENIX] ⚠️ Slack webhook failed: {e}")


def send_alerts_async(report: dict):
    """Fire both Discord and Slack alerts in background threads (non-blocking)."""
    if not report.get("anomaly_detected", False):
        return

    if DISCORD_WEBHOOK_URL:
        threading.Thread(target=send_discord_alert, args=(report,), daemon=True).start()

    if SLACK_WEBHOOK_URL:
        threading.Thread(target=send_slack_alert, args=(report,), daemon=True).start()
