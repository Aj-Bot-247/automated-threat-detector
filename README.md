# 🛡️ DevSecOps Anomaly Detection Engine (HNG Stage 3)

A production-grade, self-healing security engine that actively monitors web traffic, detects statistical anomalies in real-time, and automatically blocks malicious actors at the kernel level.

**Live Dashboard:** [http://stage3-anjo.duckdns.org:5000](http://stage3-anjo.duckdns.org:5000)

## 🧠 Core Architecture & Logic

Instead of relying on hard-coded rate limits (which break if a website goes viral), this engine uses a **Rolling Z-Score Algorithm** to determine what "normal" traffic looks like. 

1. **The Sliding Window:** The engine tracks all incoming requests over a moving 60-second conveyor belt.
2. **The Dynamic Baseline:** Every minute, it calculates the *Effective Mean* and *Standard Deviation* of the traffic. This becomes the server's "resting heartbeat."
3. **The Trapdoor:** If a single IP address spikes beyond a Z-Score of `3.0` (meaning a 99.7% statistical certainty of an anomaly), the engine classifies it as an attack.

## 🚀 Key Features & Evidence

### 1. Real-Time Telemetry & Dynamic Baseline
The Flask dashboard provides live tracking of CPU/Memory usage, active bans, and the shifting traffic baseline.
![Dynamic Baseline Proof](screenshots/dynamic-baseline-proof.png)

**Live Dashboard View of an Active Ban:**
![Dashboard Active Ban](screenshots/dashboard-active-ban.png)

### 2. Automated Slack Alerting & Recovery
When an attack is detected, the engine instantly fires a webhook to Slack with the attacker's IP and exact Z-Score. After a standard 10-minute penalty box (600s), a background worker automatically unbans the IP to ensure legitimate users aren't locked out forever.
![Slack Automation Cycle](screenshots/slack-automation-cycle.png)

### 3. Kernel-Level Firewall Blocking (iptables)
Instead of just blocking requests at the application layer, the engine interfaces directly with Ubuntu's `iptables` to drop the attacker's network packets entirely, saving server resources.
![Iptables Drop Rule](screenshots/iptables-drop-rule.png)

### 4. Immutable Audit Logging
Every baseline recalculation, ban, and unban event is written to a structured audit log for post-incident forensics.
![Audit Log Z-Score](screenshots/audit-log-zscore.png)

### 🏆 Bonus: Catching a Real Attack in the Wild
While finalizing this deployment, a random automated scanner on the internet attempted to probe the server. The engine instantly detected the unnatural spike, calculated the Z-Score, and dropped a kernel block on the attacker while I was away from my keyboard.
![Real-World Attack Blocked](screenshots/slack-rogue-attacker.png)

## 🛠️ Tech Stack
* **Python 3 daemon** (Background monitoring & math logic)
* **Flask** (Live Web Dashboard)
* **UFW / iptables** (Kernel packet filtering)
* **Slack API** (Real-time incident response)