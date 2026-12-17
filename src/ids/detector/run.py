import argparse
import queue
import threading
import tkinter as tk

from ..common.config import load_config
from .capture import start_capture
from .windowing import run_flow_table
from .inference import Detector
from .logger import PredictionLogger
from .labeling import Labeler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/detector.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)

    detector = Detector(cfg["model_path"], cfg["threshold"])
    logger = PredictionLogger(cfg["log_path"])
    labeler = Labeler()

    packet_queue: queue.Queue = queue.Queue()
    flow_queue: queue.Queue = queue.Queue()
    result_queue: queue.Queue = queue.Queue()
    stop_event = threading.Event()

    t_capture = threading.Thread(
        target=start_capture, args=(packet_queue, stop_event),
        kwargs={"iface": cfg.get("iface"), "bpf_filter": cfg.get("bpf_filter", "tcp or udp")},
        daemon=True,
    )
    t_windowing = threading.Thread(
        target=run_flow_table, args=(packet_queue, flow_queue, stop_event), daemon=True,
    )

    def _inference_loop():
        while not stop_event.is_set():
            try:
                flow_row = flow_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            result = detector.predict(flow_row)
            flow_id = logger.log(flow_row, result)
            labeler.register(flow_id, result["prediction"])
            result_queue.put({**result, "flow_id": flow_id,
                               "orig_ip": flow_row["_orig_ip"], "orig_port": flow_row["_orig_port"],
                               "resp_ip": flow_row["_resp_ip"], "resp_port": flow_row["_resp_port"]})

    t_inference = threading.Thread(target=_inference_loop, daemon=True)

    t_capture.start()
    t_windowing.start()
    t_inference.start()

    root = tk.Tk()
    DetectorGUI_instance = __import__("ids.detector.gui", fromlist=["DetectorGUI"]).DetectorGUI
    DetectorGUI_instance(root, result_queue, labeler)

    def _on_close():
        stop_event.set()
        logger.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", _on_close)
    root.mainloop()


if __name__ == "__main__":
    main()