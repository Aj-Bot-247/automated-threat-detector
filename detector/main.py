import time
import threading
import yaml
import json
from baseline import BaselineTracker
from monitor import tail_log
from detector import analyze_traffic
from blocker import ban_ip, get_active_bans
from unbanner import unban_worker
from notifier import send_slack_alert, audit_log
from dashboard import start_dashboard

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

tracker = BaselineTracker(window_seconds=config['window_seconds'], baseline_minutes=config['baseline_minutes'])

def background_math_worker():
    while True:
        time.sleep(60)
        tracker.update_baseline()
        tracker.clean_old_data(time.time())
        audit_log("BASELINE_RECALC", "SYSTEM", "Rolling Window", tracker.current_mean, tracker.current_stddev, 0)

def run_engine():
    print(f"🚀 Engine started. Tailing {config['log_file']}...")
    threading.Thread(target=background_math_worker, daemon=True).start()
    threading.Thread(target=unban_worker, args=(get_active_bans(),), daemon=True).start()

    print("📊 Starting Live Dashboard on port 5000...")
    start_dashboard(tracker, port=5000)

    for line in tail_log(config['log_file']):
        try:
            data = json.loads(line)
            ip = data.get("http_x_forwarded_for") or data.get("source_ip")
            if not ip: continue
            ip = str(ip).split(',')[0].strip()

            timestamp = time.time()
            tracker.add_request(ip, timestamp, data.get("status", 200))

            global_rate, ip_rate, ip_error_rate = tracker.get_current_rates(ip)

            status, condition_msg = analyze_traffic(tracker, ip, global_rate, ip_rate, ip_error_rate)

            if status == "GLOBAL_SURGE":
                import os
                msg = f"⚠️ *GLOBAL SURGE DETECTED*\\nRate: {global_rate:.2f} req/s (Baseline: {tracker.current_mean:.2f})"
                os.system(f"curl -X POST -H 'Content-type: application/json' --data '{{\"text\":\"{msg}\"}}' {config['slack_webhook_url']}")
            elif status == "IP_ANOMALY":
                 ban_ip(ip, condition_msg, ip_rate, tracker.current_mean)

        except json.JSONDecodeError:
            continue

if __name__ == "__main__":
    run_engine()
