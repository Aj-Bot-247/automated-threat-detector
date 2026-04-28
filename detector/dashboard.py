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
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: monospace; background: #121212; color: #00ff00; padding: 20px; }
        .card { border: 1px solid #333; background: #1e1e1e; padding: 15px; margin-bottom: 20px; border-radius: 5px; }
        h1, h3 { margin-top: 0; color: #00ffcc; }
        ul { list-style-type: none; padding-left: 0; }
        li { padding: 5px 0; border-bottom: 1px solid #333; }
        canvas { background: #1e1e1e; border: 1px solid #333; padding: 10px; margin-top: 10px; }
    </style>
</head>
<body>
    <h1>🛡️ HNG DevSecOps Anomaly Detector</h1>
    
    <div class="card">
        <h3>📊 System Status</h3>
        <p>Uptime: <b>{{ uptime }}</b> seconds</p>
        <p>CPU Usage: <b>{{ cpu }}%</b></p>
        <p>Memory Usage: <b>{{ memory }}%</b></p>
        <p>Effective Mean: <b>{{ mean }}</b> req/s | StdDev: <b>{{ stddev }}</b></p>
    </div>

    <div class="card">
        <h3>📈 Baseline History (Hourly Slots)</h3>
        <canvas id="baselineChart" width="800" height="200"></canvas>
    </div>

    <div class="card">
        <h3>🚨 Active Bans</h3>
        <ul>
            {% for ip, data in bans.items() %}
                {% if data.unban_time > 0 %}
                    <li style="color: #ff4444;">{{ ip }} - Unban at: {{ data.unban_time }} (Offense Lvl: {{ data.offense_level }})</li>
                {% endif %}
            {% else %}
                <li>No active bans. Server is secure.</li>
            {% endfor %}
        </ul>
    </div>

    <script>
        // Parse the hourly history data passed from Flask
        const rawHistory = {{ history | tojson | safe }};
        const labels = Object.keys(rawHistory);
        const dataPoints = labels.map(hour => {
            const rates = rawHistory[hour];
            // Calculate average for the hour to plot
            return rates.length > 0 ? (rates.reduce((a, b) => a + b, 0) / rates.length).toFixed(2) : 0;
        });

        const ctx = document.getElementById('baselineChart').getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Avg Req/s per Hour',
                    data: dataPoints,
                    borderColor: '#00ffcc',
                    backgroundColor: 'rgba(0, 255, 204, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.3
                }]
            },
            options: {
                responsive: false,
                scales: {
                    y: { beginAtZero: true, grid: { color: '#333' } },
                    x: { grid: { color: '#333' } }
                }
            }
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    global_rate, _, _ = _tracker.get_current_rates("0.0.0.0") if _tracker else (0, 0, 0)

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
        top_ips=top_ips,
        history=dict(_tracker.hourly_history) if _tracker else {} # <--- ADD THIS LINE!
    )

def start_dashboard(tracker_instance, port=5000):
    global _tracker
    _tracker = tracker_instance
    # Run the web server in a background thread so it doesn't block the log monitor
    threading.Thread(target=lambda: app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False), daemon=True).start()
