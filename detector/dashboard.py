from flask import Flask, render_template_string
import psutil
import time
import threading
from blocker import active_bans

app = Flask(__name__)
_tracker = None
_start_time = time.time()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>HNG Anomaly Detector Dashboard</title>
    <meta http-equiv="refresh" content="3">
    <style>
        body { font-family: monospace; background: #121212; color: #00ff00; padding: 20px; }
        .card { border: 1px solid #333; background: #1e1e1e; padding: 15px; margin-bottom: 20px; border-radius: 5px; }
        h1, h3 { margin-top: 0; color: #00ffcc; }
        ul { list-style-type: none; padding-left: 0; }
        li { padding: 5px 0; border-bottom: 1px solid #333; }
    </style>
</head>
<body>
    <h1>�️ HNG DevSecOps Anomaly Detector</h1>

    <div class="card">
        <h3>� System Status</h3>
        <p>Uptime: <b>{{ uptime }}</b> seconds</p>
        <p>CPU Usage: <b>{{ cpu }}%</b></p>
        <p>Memory Usage: <b>{{ memory }}%</b></p>
    </div>

    <div class="card">
        <h3>� Traffic Metrics (Last 60s)</h3>
        <p>Global Rate: <b>{{ global_rate }}</b> req/s</p>
        <p>Effective Mean: <b>{{ mean }}</b> req/s</p>
        <p>Standard Deviation: <b>{{ stddev }}</b></p>
    </div>

    <div class="card">
        <h3>� Active Bans ({{ bans|length }})</h3>
        <ul>
        {% for ip, data in bans.items() %}
            {% if data.unban_time != -1 and data.unban_time > 0 %}
            <li>� {{ ip }} (Unbans in {{ (data.unban_time - current_time)|round|int }}s)</li>
            {% elif data.unban_time == -1 %}
            <li>� {{ ip }} (Permanent Ban)</li>
            {% endif %}
        {% else %}
            <li>No active bans. Server is safe.</li>
        {% endfor %}
        </ul>
    </div>

    <div class="card">
        <h3>� Top 10 Source IPs (Last 60s)</h3>
        <ul>
        {% for ip, count in top_ips %}
            <li>{{ ip }} &mdash; {{ count }} requests</li>
        {% else %}
            <li>No traffic in the last 60 seconds.</li>
        {% endfor %}
        </ul>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    global_rate, _ = _tracker.get_current_rates("0.0.0.0") if _tracker else (0, 0)

    top_ips = []
    if _tracker:
        counts = {ip: len(reqs) for ip, reqs in _tracker.ip_requests.items()}
        top_ips = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]

    return render_template_string(HTML_TEMPLATE,
        uptime=int(time.time() - _start_time),
        cpu=psutil.cpu_percent(),
        memory=psutil.virtual_memory().percent,
        global_rate=round(global_rate, 2),
        mean=round(_tracker.current_mean if _tracker else 0, 2),
        stddev=round(_tracker.current_stddev if _tracker else 0, 2),
        bans=active_bans,
        current_time=time.time(),
        top_ips=top_ips
    )

def start_dashboard(tracker_instance, port=5000):
    global _tracker
    _tracker = tracker_instance
    # Run the web server in a background thread so it doesn't block the log monitor
    threading.Thread(target=lambda: app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False), daemon=True).start()