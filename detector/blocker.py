import subprocess
import threading
import time
import yaml
from notifier import send_slack_alert, audit_log

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

ban_schedule = config.get("ban_schedule", [600, 1800, 7200, -1])

# Tracking: ip -> {"unban_time": float, "offense_level": int}
active_bans = {}

def ban_ip(ip, condition, rate, baseline):
    if ip in active_bans and active_bans[ip]["unban_time"] > time.time():
        return # Already banned

    # Determine penalty tier
    offense_level = active_bans.get(ip, {}).get("offense_level", 0)

    if offense_level >= len(ban_schedule):
        offense_level = len(ban_schedule) - 1

    duration = ban_schedule[offense_level]

    # Execute Iptables command
    try:
        subprocess.run(["sudo", "iptables", "-A", "INPUT", "-s", ip, "-j", "DROP"], check=True)
    except subprocess.CalledProcessError:
        print(f"Failed to execute iptables for {ip}")
        return

    # Log & Alert
    unban_time = time.time() + duration if duration > 0 else -1
    active_bans[ip] = {"unban_time": unban_time, "offense_level": offense_level + 1}

    dur_str = f"{duration}s" if duration > 0 else "Permanent"
    audit_log("BAN", ip, condition, rate, baseline, dur_str)

    msg = f"� *BANNED IP:* {ip}\n*Condition:* {condition}\n*Rate:* {rate:.2f} req/s (Baseline: {baseline:.2f})\n*Duration:* {dur_str}"
    send_slack_alert(msg)

def unban_worker():
    """Background thread that automatically releases bans when time expires."""
    while True:
        current_time = time.time()
        for ip, data in list(active_bans.items()):
            if data["unban_time"] != -1 and current_time >= data["unban_time"]:
                try:
                    subprocess.run(["sudo", "iptables", "-D", "INPUT", "-s", ip, "-j", "DROP"], check=True)
                    audit_log("UNBAN", ip, "Time Expired", 0, 0, 0)
                    send_slack_alert(f"✅ *UNBANNED IP:* {ip} (Ban duration expired)")
                    data["unban_time"] = 0 # Mark as inactive but keep offense level history
                except:
                    pass
        time.sleep(5)

# Start auto-unban background thread immediately
threading.Thread(target=unban_worker, daemon=True).start()