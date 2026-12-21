import os
import time
import threading
import psutil

START_TIME = time.time()
process = psutil.Process(os.getpid())
stats = {
    "conversions_total": 0,
    "conversions_failed": 0,
    "csv_to_json": 0,
    "json_to_csv": 0
}
stats_lock = threading.Lock()

def record_conversion(direction: str, success: bool):
    with stats_lock:
        if success:
            stats["conversions_total"] += 1
            if direction == "csv_to_json":
                stats["csv_to_json"] += 1
            elif direction == "json_to_csv":
                stats["json_to_csv"] += 1
        else:
            stats["conversions_failed"] += 1

def get_metrics():
    with stats_lock:
        conversion_stats = stats.copy()
    memory_info = process.memory_info()
    return {
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "cpu_percent": process.cpu_percent(interval=None),
        "memory_mb": round(memory_info.rss / (1024 * 1024), 2),
        **conversion_stats
    }
