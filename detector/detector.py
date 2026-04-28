import yaml

with open("config.yaml", "r") as f:
    config = yaml.safe_load(f)

def analyze_traffic(tracker, ip, global_rate, ip_rate, ip_error_rate):
    """Analyzes rates against the baseline and returns an anomaly condition if one exists."""
    
    # 1. Error Surge Check: Dynamically tighten threshold
    threshold_multiplier = 1.0
    if tracker.current_error_mean > 0 and ip_error_rate > (tracker.current_error_mean * 3):
         threshold_multiplier = 0.5 # Tighten threshold by 50%

    # 2. Global Surge
    if global_rate > (tracker.current_mean * config['spike_multiplier']) and global_rate > 10:
        return "GLOBAL_SURGE", f"Global Surge Detected. Rate: {global_rate:.2f}"

    # 3. Per-IP Z-Score Anomaly
    adjusted_z_threshold = config['z_score_threshold'] * threshold_multiplier
    z_score = tracker.calculate_z_score(ip_rate)
    
    if z_score > adjusted_z_threshold and ip_rate > 5:
         return "IP_ANOMALY", f"Z-Score {z_score:.2f} > {adjusted_z_threshold:.2f}"

    # 4. Per-IP Spike Anomaly
    adjusted_spike_threshold = config['spike_multiplier'] * threshold_multiplier
    if ip_rate > (tracker.current_mean * adjusted_spike_threshold) and ip_rate > 5:
         return "IP_ANOMALY", f"Spike > {adjusted_spike_threshold}x Baseline"

    return "NORMAL", None
