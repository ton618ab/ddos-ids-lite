import time
import pandas as pd

from ..common.bundle import load_bundle
from ..common.features import FEATURE_NAMES


class Detector:
    def __init__(self, model_path: str, threshold: float):
        self.bundle = load_bundle(model_path)
        self.pipeline = self.bundle["pipeline"]
        self.median = self.bundle["median"]
        self.threshold = threshold
        self.model_version = self.bundle["trained_at"]

    def predict(self, flow_row: dict) -> dict:
        x = {f: flow_row.get(f, None) for f in FEATURE_NAMES}
        df = pd.DataFrame([x])[FEATURE_NAMES]
        df = df.fillna(self.median)

        t0 = time.perf_counter()
        proba = float(self.pipeline.predict_proba(df)[0, 1])
        inference_ms = (time.perf_counter() - t0) * 1000

        return {
            "probability": proba,
            "prediction": "ATAQUE" if proba >= self.threshold else "NORMAL",
            "threshold": self.threshold,
            "inference_ms": inference_ms,
            "model_version": self.model_version,
        }