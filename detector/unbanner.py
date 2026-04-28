import time
import subprocess
from notifier import send_slack_alert, audit_log

def unban_worker(active_bans):
    """Background thread that automatically releases bans when time expires."""
    while True:
        current_time = time.time()
        for ip, data in list(active_bans.items()):
            if data["unban_time"] != -1 and current_time >= data["unban_time"]:
                try:
                    subprocess.run(["sudo", "iptables", "-D", "INPUT", "-s", ip, "-j", "DROP"], check=True)
                    audit_log("UNBAN", ip, "Time Expired", 0, 0, 0)
                    send_slack_alert(f"✅ *UNBANNED IP:* {ip} (Ban duration expired)")
                    data["unban_time"] = 0 # Mark as inactive
                except Exception as e:
                    print(f"Error unbanning {ip}: {e}")
        time.sleep(5)