import time
import numpy as np
from collections import deque, defaultdict
import datetime

class BaselineTracker:
    def __init__(self, window_seconds=60, baseline_minutes=30):
        self.window_seconds = window_seconds
        self.baseline_seconds = baseline_minutes * 60

        self.global_requests = deque()
        self.ip_requests = defaultdict(deque)
        self.ip_errors = defaultdict(deque)
        self.global_errors = deque()

        # Track history per hour
        self.hourly_history = defaultdict(list)
        self.current_mean = 1.0
        self.current_stddev = 0.1
        self.current_error_mean = 0.0

    def get_current_hour(self):
        return datetime.datetime.now().strftime("%Y-%m-%d %H")

    def add_request(self, ip, timestamp, status_code):
        self.global_requests.append(timestamp)
        self.ip_requests[ip].append(timestamp)
        if int(status_code) >= 400:
            self.ip_errors[ip].append(timestamp)
            self.global_errors.append(timestamp)

    def clean_old_data(self, current_time):
        cutoff = current_time - self.window_seconds
        while self.global_requests and self.global_requests[0] < cutoff:
            self.global_requests.popleft()
        while self.global_errors and self.global_errors[0] < cutoff:
            self.global_errors.popleft()

        for ip in list(self.ip_requests.keys()):
            while self.ip_requests[ip] and self.ip_requests[ip][0] < cutoff:
                self.ip_requests[ip].popleft()
            if not self.ip_requests[ip]:
                del self.ip_requests[ip]
                
        for ip in list(self.ip_errors.keys()):
            while self.ip_errors[ip] and self.ip_errors[ip][0] < cutoff:
                self.ip_errors[ip].popleft()
            if not self.ip_errors[ip]:
                del self.ip_errors[ip]

    def get_current_rates(self, ip):
        global_rate = len(self.global_requests) / self.window_seconds
        ip_rate = len(self.ip_requests.get(ip, [])) / self.window_seconds
        ip_error_rate = len(self.ip_errors.get(ip, [])) / self.window_seconds
        return global_rate, ip_rate, ip_error_rate

    def update_baseline(self):
        global_rate = len(self.global_requests) / self.window_seconds
        global_error_rate = len(self.global_errors) / self.window_seconds
        current_hour = self.get_current_hour()
        
        self.hourly_history[current_hour].append(global_rate)

        # Prefer the current hour's baseline if it has enough data (e.g., > 5 mins)
        if len(self.hourly_history[current_hour]) > 5:
            history_to_use = self.hourly_history[current_hour]
        else:
            # Fallback to flattening all available recent history
            history_to_use = [rate for hour_data in list(self.hourly_history.values())[-2:] for rate in hour_data]

        if len(history_to_use) > 1:
            self.current_mean = np.mean(history_to_use)
            self.current_stddev = np.std(history_to_use)
            self.current_error_mean = global_error_rate # Simplified error baseline
            if self.current_stddev == 0:
                self.current_stddev = 0.1

    def calculate_z_score(self, current_rate):
        return (current_rate - self.current_mean) / self.current_stddev