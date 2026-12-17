import queue
import tkinter as tk
from tkinter import ttk

from .labeling import Labeler


class DetectorGUI:
    def __init__(self, root: tk.Tk, result_queue: queue.Queue, labeler: Labeler):
        self.result_queue = result_queue
        self.labeler = labeler
        self.last_flow_id: str | None = None

        root.title("DDoS IDS Lite")

        self.estado_var = tk.StringVar(value="Esperando tráfico...")
        ttk.Label(root, textvariable=self.estado_var, font=("Segoe UI", 14)).pack(pady=10)

        self.detalle = tk.Text(root, height=15, width=70, state="disabled")
        self.detalle.pack(padx=10, pady=5)

        frame = ttk.Frame(root)
        frame.pack(pady=5)
        ttk.Button(frame, text="✔ NORMAL REAL",
                   command=lambda: self._evaluar(False)).grid(row=0, column=0, padx=5)
        ttk.Button(frame, text="● ATAQUE REAL",
                   command=lambda: self._evaluar(True)).grid(row=0, column=1, padx=5)

        self.metricas_var = tk.StringVar(value="Sin evaluaciones aún.")
        ttk.Label(root, textvariable=self.metricas_var).pack(pady=10)

        root.after(200, self._poll_queue)

    def _log(self, texto: str):
        self.detalle.configure(state="normal")
        self.detalle.insert("end", texto + "\n")
        self.detalle.see("end")
        self.detalle.configure(state="disabled")

    def _evaluar(self, es_ataque: bool):
        if self.last_flow_id is None:
            return
        ok, mensaje = self.labeler.evaluar_prediccion(self.last_flow_id, es_ataque)
        self._log(mensaje if ok else f"[AVISO] {mensaje}")
        m = self.labeler.obtener_metricas()
        self.metricas_var.set(
            f"Accuracy {m['accuracy']:.1%} | Precision {m['precision']:.1%} | "
            f"Recall {m['recall']:.1%} | F1 {m['f1']:.1%} | "
            f"TP {m['tp']} FP {m['fp']} TN {m['tn']} FN {m['fn']}"
        )

    def _poll_queue(self):
        try:
            while True:
                item = self.result_queue.get_nowait()
                self.last_flow_id = item["flow_id"]
                self.estado_var.set(
                    f"{item['prediction']}  ({item['probability']:.1%})  "
                    f"ID: {item['flow_id']}"
                )
                self._log(
                    f"[{item['flow_id']}] {item['orig_ip']}:{item['orig_port']} -> "
                    f"{item['resp_ip']}:{item['resp_port']} | "
                    f"prob {item['probability']:.1%} | {item['inference_ms']:.1f} ms"
                )
        except queue.Empty:
            pass
        finally:
            self.detalle.after(200, self._poll_queue)