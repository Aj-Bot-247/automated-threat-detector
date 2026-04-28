import requests
import yaml
import time
from datetime import datetime

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

def audit_log(action, ip, condition, rate, baseline, duration):
    """Writes the required structured audit log format."""
    timestamp = datetime.utcnow().isoformat() + "Z"
    log_line = f"[{timestamp}] {action} {ip} | {condition} | {rate:.2f} | {baseline:.2f} | {duration}\n"
    with open("audit.log", "a") as f:
        f.write(log_line)
    print(log_line.strip())

def send_slack_alert(message):
    url = config.get("slack_webhook_url")
    if not url or url == "YOUR_SLACK_WEBHOOK_HERE":
        print(f"[SLACK ALERT PENDING WEBHOOK]:\n{message}")
        return
    try:
        requests.post(url, json={"text": message})
    except Exception as e:
        print(f"Failed to send Slack alert: {e}")