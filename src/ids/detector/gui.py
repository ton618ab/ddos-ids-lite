import queue
import tkinter as tk
from tkinter import ttk

import psutil

from .labeling import Labeler

COLOR_FONDO = "#1e1e1e"
COLOR_TEXTO = "#e0e0e0"
COLOR_VERDE = "#1f8a3b"
COLOR_AMARILLO = "#b8860b"
COLOR_ROJO = "#b03030"
COLOR_PANEL = "#2a2a2a"

DESCRIPCIONES = {
    "verde": "Trafico normal. Patron consistente con uso cotidiano de la red.",
    "amarillo": "Trafico sospechoso. Se acerca al umbral de decision, vigilar.",
    "rojo": "Posible ataque. Probabilidad por encima del umbral configurado.",
}


class DetectorGUI:
    def __init__(self, root: tk.Tk, result_queue: queue.Queue, labeler: Labeler):
        self.root = root
        self.result_queue = result_queue
        self.labeler = labeler
        self.last_flow_id = None
        self.total_flujos = 0

        self._proceso = psutil.Process()
        self._proceso.cpu_percent()

        root.title("DDoS IDS Lite")
        root.configure(bg=COLOR_FONDO)
        root.geometry("640x560")

        ttk.Label(root, text="DDoS IDS Lite", font=("Segoe UI", 16, "bold"),
                  background=COLOR_FONDO, foreground=COLOR_TEXTO).pack(pady=(12, 4))

        self.panel_estado = tk.Frame(root, bg=COLOR_VERDE, bd=0)
        self.panel_estado.pack(fill="x", padx=16, pady=8)

        self.estado_var = tk.StringVar(value="Esperando trafico...")
        tk.Label(self.panel_estado, textvariable=self.estado_var,
                 font=("Segoe UI", 15, "bold"), bg=COLOR_VERDE, fg="white").pack(
            fill="x", pady=(10, 0))

        self.descripcion_var = tk.StringVar(value="El detector esta iniciando la captura.")
        tk.Label(self.panel_estado, textvariable=self.descripcion_var,
                 font=("Segoe UI", 10), bg=COLOR_VERDE, fg="white",
                 wraplength=580, justify="left").pack(fill="x", pady=(0, 10))

        panel_recursos = tk.Frame(root, bg=COLOR_PANEL)
        panel_recursos.pack(fill="x", padx=16, pady=4)

        self.recursos_var = tk.StringVar(value="CPU: -- % | RAM: -- MB | Flujos procesados: 0")
        tk.Label(panel_recursos, textvariable=self.recursos_var, font=("Consolas", 10),
                 bg=COLOR_PANEL, fg=COLOR_TEXTO).pack(pady=6)

        ttk.Label(root, text="Flujos recientes", background=COLOR_FONDO,
                  foreground=COLOR_TEXTO, font=("Segoe UI", 10, "bold")).pack(
            anchor="w", padx=16, pady=(8, 0))

        self.detalle = tk.Text(root, height=14, width=78, bg="#111111", fg=COLOR_TEXTO,
                                insertbackground=COLOR_TEXTO, state="disabled",
                                font=("Consolas", 9))
        self.detalle.pack(padx=16, pady=5)
        self.detalle.tag_config("rojo", foreground="#ff6b6b")
        self.detalle.tag_config("amarillo", foreground="#ffd166")
        self.detalle.tag_config("verde", foreground="#8fd19e")
        self.detalle.tag_config("aviso", foreground="#9aa0a6")

        frame_botones = tk.Frame(root, bg=COLOR_FONDO)
        frame_botones.pack(pady=6)
        ttk.Button(frame_botones, text="NORMAL REAL",
                   command=lambda: self._evaluar(False)).grid(row=0, column=0, padx=5)
        ttk.Button(frame_botones, text="ATAQUE REAL",
                   command=lambda: self._evaluar(True)).grid(row=0, column=1, padx=5)

        self.metricas_var = tk.StringVar(value="Sin evaluaciones aun.")
        ttk.Label(root, textvariable=self.metricas_var, background=COLOR_FONDO,
                  foreground=COLOR_TEXTO, font=("Consolas", 9)).pack(pady=(4, 10))

        self.root.after(200, self._poll_queue)
        self.root.after(1000, self._actualizar_recursos)

    def _nivel_riesgo(self, probability, threshold):
        if probability >= threshold:
            return "rojo"
        if probability >= threshold * 0.5:
            return "amarillo"
        return "verde"

    def _color_de(self, nivel):
        return {"verde": COLOR_VERDE, "amarillo": COLOR_AMARILLO, "rojo": COLOR_ROJO}[nivel]

    def _log(self, texto, tag=""):
        self.detalle.configure(state="normal")
        self.detalle.insert("end", texto + "\n", tag)
        self.detalle.see("end")
        self.detalle.configure(state="disabled")

    def _actualizar_recursos(self):
        cpu = self._proceso.cpu_percent()
        ram_mb = self._proceso.memory_info().rss / 1024 / 1024
        self.recursos_var.set(
            f"CPU: {cpu:4.1f}% | RAM: {ram_mb:6.1f} MB | Flujos procesados: {self.total_flujos}"
        )
        self.root.after(1000, self._actualizar_recursos)

    def _evaluar(self, es_ataque):
        if self.last_flow_id is None:
            return
        ok, mensaje = self.labeler.evaluar_prediccion(self.last_flow_id, es_ataque)
        self._log(mensaje if ok else f"[AVISO] {mensaje}", tag="" if ok else "aviso")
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
                self.total_flujos += 1
                self.last_flow_id = item["flow_id"]

                threshold = item.get("threshold", 0.5)
                nivel = self._nivel_riesgo(item["probability"], threshold)
                color = self._color_de(nivel)

                self.panel_estado.configure(bg=color)
                for widget in self.panel_estado.winfo_children():
                    widget.configure(bg=color)

                self.estado_var.set(
                    f"{item['prediction']} - {item['probability']:.1%} "
                    f"(umbral {threshold:.0%})  ID: {item['flow_id']}"
                )
                self.descripcion_var.set(DESCRIPCIONES[nivel])

                self._log(
                    f"[{item['flow_id']}] {item['orig_ip']}:{item['orig_port']} -> "
                    f"{item['resp_ip']}:{item['resp_port']} | "
                    f"prob {item['probability']:.1%} | {item['inference_ms']:.1f} ms",
                    tag=nivel,
                )
        except queue.Empty:
            pass
        finally:
            self.root.after(200, self._poll_queue)