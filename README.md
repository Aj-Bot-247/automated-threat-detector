# DevSecOps Anomaly Detection Engine (HNG Stage 3)

A robust, real-time log analysis and intrusion prevention system (IPS). This engine monitors Nginx web traffic, dynamically calculates baseline request rates, and automatically blocks malicious actors using kernel-level `iptables` while broadcasting alerts to Slack.

## 🚀 Key Features

* **Real-Time Log Tailing:** Continuously monitors Nginx access logs without heavy memory overhead.
* **Dynamic Baseline Tracking:** Calculates effective mean and standard deviation across rolling hourly windows to learn "normal" traffic patterns.
* **Dual-Threat Detection:**
  * **Z-Score Anomalies:** Detects sophisticated, slow-drip attacks that deviate from statistical norms.
  * **Global Surges:** Instantly identifies brute-force volumetric attacks (DDoS) using dynamic spike multipliers.
* **Automated Incident Response:** Directly interfaces with Linux `iptables` to drop malicious IPs and operates a background worker to unban them after a set schedule.
* **Slack Integration:** Pushes real-time alerts for Global Surges and IP-specific bans/unbans using raw `os.system` webhooks for maximum reliability.
* **Live Web Dashboard:** Flask-based UI serving real-time metrics and dynamic baseline graphs.

---

## 📸 System Evidence & Testing

### 1. Engine Execution
The daemon actively running, processing logs, and recalculating statistical baselines.
![Tool Running](./screenshots/Tool-running.png)

### 2. Live Dashboard & Dynamic Baseline
The live monitoring UI proving the system actively adjusts its baseline across different hourly slots.
![Baseline Graph](./screenshots/Baseline-graph.png)

### 3. Automated IP Banning (Slack)
Real-time notification of an IP anomaly being detected and banned.
![Ban Notification](./screenshots/Ban-slack.png)

### 4. Global Surge Detection (Slack)
System instantly identifying a volumetric spike in traffic across the entire server.
![Global Surge Alert](./screenshots/Global-alert-slack.png)

### 5. Automated Unbanning (Slack)
The background worker successfully releasing an IP after its ban duration expires.
![Unban Notification](./screenshots/Unban-slack.png)

### 6. Kernel-Level Enforcement
Proof of the Python engine successfully executing `REJECT` rules in the Linux firewall.
![iptables Drop Rule](./screenshots/Iptables-banned.png)

### 7. Structured Audit Logging
JSON-formatted audit logs recording recalibrations, bans, and system events.
![Audit Log](./screenshots/Audit-log.png)

---

## 🛠️ Configuration & Usage

The system is highly tunable via `config.yaml`:

```yaml
log_file: "/var/lib/docker/volumes/HNG-nginx-logs/_data/hng-access.log"
slack_webhook_url: "YOUR_WEBHOOK_URL_HERE"
window_seconds: 60
baseline_minutes: 30
z_score_threshold: 3.0
spike_multiplier: 5.0
error_surge_multiplier: 3.0
ban_schedule: [600, 1800, 7200, -1]

**To start the detection engine:**
```bash
python3 main.py