import threading


class Labeler:
    def __init__(self):
        self._lock = threading.Lock()
        self._records: dict[str, dict] = {}   # flow_id -> {"prediction": ..., "real": None}

    def register(self, flow_id: str, prediction: str):
        with self._lock:
            self._records[flow_id] = {"prediction": prediction, "real": None}

    def evaluar_prediccion(self, flow_id: str, es_ataque_real: bool) -> tuple[bool, str]:
        with self._lock:
            if flow_id not in self._records:
                return False, f"ID '{flow_id}' no existe."
            rec = self._records[flow_id]
            if rec["real"] is not None:
                return False, f"ID '{flow_id}' ya fue evaluado."
            rec["real"] = "ATAQUE" if es_ataque_real else "NORMAL"
            acierto = rec["real"] == rec["prediction"]
            veredicto = "ACIERTO" if acierto else "ERROR"
            return True, f"{veredicto}: predijo {rec['prediction']} y era {rec['real']}"

    def obtener_metricas(self) -> dict:
        with self._lock:
            tp = fp = tn = fn = 0
            for rec in self._records.values():
                if rec["real"] is None:
                    continue
                pred_ataque = rec["prediction"] == "ATAQUE"
                real_ataque = rec["real"] == "ATAQUE"
                if pred_ataque and real_ataque: tp += 1
                elif pred_ataque and not real_ataque: fp += 1
                elif not pred_ataque and real_ataque: fn += 1
                else: tn += 1

            total = tp + fp + tn + fn
            precision = tp / (tp + fp) if (tp + fp) else 0.0
            recall = tp / (tp + fn) if (tp + fn) else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
            accuracy = (tp + tn) / total if total else 0.0
            return {"tp": tp, "fp": fp, "tn": tn, "fn": fn,
                    "accuracy": accuracy, "precision": precision, "recall": recall, "f1": f1}