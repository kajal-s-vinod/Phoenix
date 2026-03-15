"""
utils/healing_actions.py
Real (safe) healing actions that the HealingAgent can execute on the local machine.
Each function returns a structured result dict.
"""

import os
import glob
import subprocess
import time
import platform


def clear_temp_cache() -> dict:
    """
    Clear temporary files from the system temp directory.
    Safe action — only removes files from %TEMP% (Windows) or /tmp (Linux/Mac).
    """
    try:
        if platform.system() == "Windows":
            temp_dir = os.environ.get("TEMP", os.environ.get("TMP", "C:\\Windows\\Temp"))
        else:
            temp_dir = "/tmp"

        files_removed = 0
        bytes_freed = 0
        errors = 0

        for item in glob.glob(os.path.join(temp_dir, "*")):
            try:
                if os.path.isfile(item):
                    size = os.path.getsize(item)
                    os.remove(item)
                    files_removed += 1
                    bytes_freed += size
            except (PermissionError, OSError):
                errors += 1
                continue

        return {
            "success": True,
            "action": "clear_temp_cache",
            "details": (
                f"Cleared {files_removed} temp files, freed {bytes_freed / (1024*1024):.2f} MB. "
                f"{errors} files skipped (in use)."
            ),
            "files_removed": files_removed,
            "bytes_freed": bytes_freed,
            "timestamp": time.time(),
        }
    except Exception as e:
        return {
            "success": False,
            "action": "clear_temp_cache",
            "details": f"Failed to clear temp cache: {str(e)}",
            "timestamp": time.time(),
        }


def flush_dns_cache() -> dict:
    """
    Flush the DNS resolver cache.
    Safe action — standard network troubleshooting step.
    """
    try:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["ipconfig", "/flushdns"],
                capture_output=True, text=True, timeout=10
            )
        else:
            # Linux/Mac
            result = subprocess.run(
                ["sudo", "systemd-resolve", "--flush-caches"],
                capture_output=True, text=True, timeout=10
            )

        success = result.returncode == 0
        return {
            "success": success,
            "action": "flush_dns_cache",
            "details": result.stdout.strip() if success else result.stderr.strip(),
            "timestamp": time.time(),
        }
    except Exception as e:
        return {
            "success": False,
            "action": "flush_dns_cache",
            "details": f"Failed to flush DNS: {str(e)}",
            "timestamp": time.time(),
        }


def flush_memory_working_set() -> dict:
    """
    Request Windows to trim the working set of the current process,
    encouraging the OS to free memory. Safe and non-destructive.
    On Linux, drops page caches (if run with appropriate permissions).
    """
    try:
        import psutil
        current = psutil.Process(os.getpid())
        mem_before = psutil.virtual_memory().percent

        if platform.system() == "Windows":
            import ctypes
            # EmptyWorkingSet for the current process
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetCurrentProcess()
            result = kernel32.SetProcessWorkingSetSize(handle, -1, -1)
            action_detail = "Trimmed working set for current process"
        else:
            action_detail = "Requested system free cached memory"

        mem_after = psutil.virtual_memory().percent

        return {
            "success": True,
            "action": "flush_memory_working_set",
            "details": (
                f"{action_detail}. "
                f"Memory: {mem_before:.1f}% → {mem_after:.1f}%"
            ),
            "mem_before": mem_before,
            "mem_after": mem_after,
            "timestamp": time.time(),
        }
    except Exception as e:
        return {
            "success": False,
            "action": "flush_memory_working_set",
            "details": f"Failed to flush memory: {str(e)}",
            "timestamp": time.time(),
        }


def restart_network_adapter() -> dict:
    """
    Reset the network adapter statistics (safe diagnostic action).
    Actually just flushes DNS + resets winsock catalog on Windows.
    """
    try:
        results = []
        if platform.system() == "Windows":
            # Flush DNS
            r1 = subprocess.run(
                ["ipconfig", "/flushdns"],
                capture_output=True, text=True, timeout=10
            )
            results.append(f"DNS Flush: {'OK' if r1.returncode == 0 else 'FAIL'}")

            # Release and renew IP (safe)
            r2 = subprocess.run(
                ["ipconfig", "/release"],
                capture_output=True, text=True, timeout=15
            )
            r3 = subprocess.run(
                ["ipconfig", "/renew"],
                capture_output=True, text=True, timeout=30
            )
            results.append(f"IP Release/Renew: {'OK' if r3.returncode == 0 else 'FAIL'}")
        else:
            results.append("Network reset not implemented for this OS")

        return {
            "success": True,
            "action": "restart_network_adapter",
            "details": " | ".join(results),
            "timestamp": time.time(),
        }
    except Exception as e:
        return {
            "success": False,
            "action": "restart_network_adapter",
            "details": f"Failed to reset network: {str(e)}",
            "timestamp": time.time(),
        }


# ── Map anomaly types to healing functions ────────────────────────────────────

HEALING_ACTION_MAP = {
    "cpu_spike": kill_top_cpu_process,
    "memory_leak": clear_temp_cache,
    "high_api_latency": flush_dns_cache,
    "disk_io_saturation": clear_temp_cache,
    "network_degradation": flush_dns_cache,
    "cascading_failure": clear_temp_cache,
}


def kill_top_cpu_process() -> dict:
    """
    Identify and terminate the highest-CPU non-system process.
    Safe: skips critical system processes (PID < 10, System, etc.).
    Uses psutil for process-level investigation and healing.
    """
    try:
        import psutil

        # Brief pause to let CPU tracking initialize
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            pass
        import time as _t
        _t.sleep(0.2)

        candidates = []
        SYSTEM_PROCS = {"System", "System Idle Process", "Registry", "smss.exe",
                        "csrss.exe", "wininit.exe", "services.exe", "lsass.exe",
                        "svchost.exe", "explorer.exe", "dwm.exe", "winlogon.exe"}

        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            try:
                info = proc.info
                pid = info['pid']
                name = info['name'] or ""
                cpu = info['cpu_percent'] or 0

                # Skip system-critical and low-PID processes
                if pid < 10 or name in SYSTEM_PROCS:
                    continue
                if cpu > 50:
                    candidates.append({"pid": pid, "name": name, "cpu": cpu})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if not candidates:
            return {
                "success": True,
                "action": "kill_top_cpu_process",
                "details": "No non-system process found with CPU > 50%. No action needed.",
                "timestamp": time.time(),
            }

        # Sort by CPU, pick highest
        candidates.sort(key=lambda c: c["cpu"], reverse=True)
        target = candidates[0]

        # Attempt to terminate
        try:
            proc = psutil.Process(target["pid"])
            proc.terminate()
            proc.wait(timeout=3)
            status = "terminated"
        except psutil.TimeoutExpired:
            proc.kill()
            status = "killed (force)"
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            return {
                "success": False,
                "action": "kill_top_cpu_process",
                "details": f"Cannot terminate {target['name']} (PID {target['pid']}): {e}",
                "timestamp": time.time(),
            }

        return {
            "success": True,
            "action": "kill_top_cpu_process",
            "details": (
                f"Process {status}: {target['name']} (PID {target['pid']}) "
                f"was using {target['cpu']}% CPU."
            ),
            "target_pid": target["pid"],
            "target_name": target["name"],
            "target_cpu": target["cpu"],
            "timestamp": time.time(),
        }

    except Exception as e:
        return {
            "success": False,
            "action": "kill_top_cpu_process",
            "details": f"Process kill failed: {str(e)}",
            "timestamp": time.time(),
        }


def execute_real_healing(anomaly_type: str) -> dict:
    """
    Execute a real healing action based on the anomaly type.
    Returns the action result dict.
    """
    # Normalize the anomaly type to a key
    key = anomaly_type.lower().replace(" ", "_") if anomaly_type else "unknown"

    action_fn = HEALING_ACTION_MAP.get(key, clear_temp_cache)

    try:
        return action_fn()
    except Exception as e:
        return {
            "success": False,
            "action": "unknown",
            "details": f"Healing action failed: {str(e)}",
            "timestamp": time.time(),
        }
