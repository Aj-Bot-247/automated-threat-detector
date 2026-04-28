import time
import numpy as np
from collections import deque, defaultdict

class BaselineTracker:
    def __init__(self, window_seconds=60, baseline_minutes=30):
        self.window_seconds = window_seconds
        self.baseline_seconds = baseline_minutes * 60

        self.global_requests = deque()
        self.ip_requests = defaultdict(deque)
        self.ip_errors = defaultdict(deque)

        self.history_rates = deque(maxlen=self.baseline_seconds)
        self.current_mean = 1.0
        self.current_stddev = 0.1

    def add_request(self, ip, timestamp, status_code):
        self.global_requests.append(timestamp)
        self.ip_requests[ip].append(timestamp)
        if int(status_code) >= 400:
            self.ip_errors[ip].append(timestamp)

    def clean_old_data(self, current_time):
        cutoff = current_time - self.window_seconds
        while self.global_requests and self.global_requests[0] < cutoff:
            self.global_requests.popleft()

        for ip in list(self.ip_requests.keys()):
            while self.ip_requests[ip] and self.ip_requests[ip][0] < cutoff:
                self.ip_requests[ip].popleft()
            if not self.ip_requests[ip]:
                del self.ip_requests[ip]

    def get_current_rates(self, ip):
        global_rate = len(self.global_requests) / self.window_seconds
        ip_rate = len(self.ip_requests.get(ip, [])) / self.window_seconds
        return global_rate, ip_rate

    def update_baseline(self):
        global_rate = len(self.global_requests) / self.window_seconds
        self.history_rates.append(global_rate)

        if len(self.history_rates) > 1:
            self.current_mean = np.mean(self.history_rates)
            self.current_stddev = np.std(self.history_rates)
            if self.current_stddev == 0:
                self.current_stddev = 0.1

    def calculate_z_score(self, current_rate):
        return (current_rate - self.current_mean) / self.current_stddev