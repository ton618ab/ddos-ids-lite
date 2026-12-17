import csv
import datetime
import os
import threading
import uuid

import psutil

from ..common.features import FEATURE_NAMES

FIELDNAMES = [
    "flow_id", "timestamp", "orig_ip", "orig_port", "resp_ip", "resp_port", "proto",
    "duration_sec", "probability", "threshold", "prediction",
    "inference_ms", "cpu_percent", "ram_mb", "model_version",
] + FEATURE_NAMES


class PredictionLogger:
    def __init__(self, csv_path: str):
        self._lock = threading.Lock()
        self._process = psutil.Process()
        new_file = not os.path.exists(csv_path)
        os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
        self._fh = open(csv_path, "a", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._fh, fieldnames=FIELDNAMES)
        if new_file:
            self._writer.writeheader()
            self._fh.flush()

    def log(self, flow_row: dict, result: dict) -> str:
        flow_id = str(uuid.uuid4())[:8]
        record = {
            "flow_id": flow_id,
            "timestamp": datetime.datetime.now().isoformat(),
            "orig_ip": flow_row["_orig_ip"], "orig_port": flow_row["_orig_port"],
            "resp_ip": flow_row["_resp_ip"], "resp_port": flow_row["_resp_port"],
            "proto": flow_row["_proto"], "duration_sec": round(flow_row["_duration_sec"], 3),
            "probability": round(result["probability"], 4),
            "threshold": result["threshold"], "prediction": result["prediction"],
            "inference_ms": round(result["inference_ms"], 2),
            "cpu_percent": self._process.cpu_percent(),
            "ram_mb": round(self._process.memory_info().rss / 1024 / 1024, 1),
            "model_version": result["model_version"],
        }
        for f in FEATURE_NAMES:
            record[f] = flow_row.get(f)

        with self._lock:
            self._writer.writerow(record)
            self._fh.flush()
        return flow_id

    def close(self):
        self._fh.close()