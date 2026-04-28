import time
import json
import os
import yaml
import threading
from baseline import BaselineTracker
from blocker import ban_ip
from notifier import send_slack_alert, audit_log
from dashboard import start_dashboard # <--- WE IMPORT IT HERE

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

tracker = BaselineTracker(window_seconds=config['window_seconds'], baseline_minutes=config['baseline_minutes'])

def background_math_worker():
    while True:
        time.sleep(60)
        tracker.update_baseline()
        tracker.clean_old_data(time.time())
        audit_log("BASELINE_RECALC", "SYSTEM", "Rolling Window", tracker.current_mean, tracker.current_stddev, 0)

def tail_log(filepath):
    with open(filepath, 'r') as f:
        f.seek(0, os.SEEK_END)
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.1)
                continue
            yield line

def run_engine():
    print(f"� Engine started. Tailing {config['log_file']}...")
    threading.Thread(target=background_math_worker, daemon=True).start()

    # WE START THE DASHBOARD HERE
    print("� Starting Live Dashboard on port 5000...")
    start_dashboard(tracker, port=5000)

    for line in tail_log(config['log_file']):
        try:
            data = json.loads(line)
            ip = data.get("http_x_forwarded_for") or data.get("source_ip")
            if not ip: continue
            ip = str(ip).split(',')[0].strip()

            timestamp = time.time()
            tracker.add_request(ip, timestamp, data.get("status", 200))

            global_rate, ip_rate = tracker.get_current_rates(ip)

            if global_rate > (tracker.current_mean * config['spike_multiplier']) and global_rate > 10:
                send_slack_alert(f"⚠️ *GLOBAL SURGE DETECTED*\nRate: {global_rate:.2f} req/s (Baseline: {tracker.current_mean:.2f})")

            z_score = tracker.calculate_z_score(ip_rate)
            if z_score > config['z_score_threshold'] and ip_rate > 5:
                ban_ip(ip, f"Z-Score {z_score:.2f} > {config['z_score_threshold']}", ip_rate, tracker.current_mean)
                continue

            if ip_rate > (tracker.current_mean * config['spike_multiplier']) and ip_rate > 5:
                ban_ip(ip, f"Spike > {config['spike_multiplier']}x Baseline", ip_rate, tracker.current_mean)

        except json.JSONDecodeError:
            continue

if __name__ == "__main__":
    run_engine()