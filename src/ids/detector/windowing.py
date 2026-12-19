import queue
import threading
import time

from ..common.features import FEATURE_NAMES

FLOW_TIMEOUT_SEC = 10        # un flujo sin paquetes nuevos durante este tiempo se cierra
CHECK_INTERVAL_SEC = 2

def _es_trafico_multicast_o_broadcast(pkt: dict) -> bool:
    """Tráfico multicast/broadcast (mDNS, SSDP, descubrimiento de dispositivos)
    nunca es un ataque dirigido: por definición va a todos los dispositivos
    de la red, no a una víctima específica. Se excluye antes de clasificar."""
    dst_ip = pkt["dst_ip"]
    dport = pkt["dport"]

    # Rango multicast IPv4: 224.0.0.0 a 239.255.255.255
    primer_octeto = int(dst_ip.split(".")[0])
    if 224 <= primer_octeto <= 239:
        return True

    # Broadcast de red local típico
    if dst_ip.endswith(".255"):
        return True

    # Puertos de descubrimiento de dispositivos conocidos
    puertos_descubrimiento = {5353, 1900, 137, 138}  # mDNS, SSDP, NetBIOS
    if dport in puertos_descubrimiento:
        return True

    return False
    
class _FlowStats:
    def __init__(self, pkt: dict):
        self.orig_ip, self.orig_port = pkt["src_ip"], pkt["sport"]
        self.resp_ip, self.resp_port = pkt["dst_ip"], pkt["dport"]
        self.proto = pkt["proto"]
        self.first_ts = self.last_ts = pkt["ts"]
        self.fwd_lengths, self.bwd_lengths = [], []
        self.fwd_count = self.bwd_count = 0
        self.ack_count = self.urg_count = 0
        self.fwd_act_data = 0
        self.update(pkt)

    def _is_forward(self, pkt) -> bool:
        return pkt["src_ip"] == self.orig_ip and pkt["sport"] == self.orig_port

    def update(self, pkt: dict):
        self.last_ts = pkt["ts"]
        self.ack_count += pkt["ack"]
        self.urg_count += pkt["urg"]
        if self._is_forward(pkt):
            self.fwd_count += 1
            self.fwd_lengths.append(pkt["payload_len"])
            if pkt["payload_len"] > 0:
                self.fwd_act_data += 1
        else:
            self.bwd_count += 1
            self.bwd_lengths.append(pkt["payload_len"])

    def to_feature_row(self) -> dict:
        duration = max(self.last_ts - self.first_ts, 1e-6)
        row = {
            "ACK Flag Count": self.ack_count,
            "URG Flag Count": self.urg_count,
            "Bwd Packets/s": self.bwd_count / duration,
            "Bwd Packet Length Max": max(self.bwd_lengths, default=0),
            "Fwd Packet Length Min": min(self.fwd_lengths, default=0),
            "Fwd Act Data Packets": self.fwd_act_data,
        }
        missing = [f for f in FEATURE_NAMES if f not in row]
        if missing:
            raise RuntimeError(f"windowing.py no calcula estas variables: {missing}")
        row["_orig_ip"] = self.orig_ip
        row["_resp_ip"] = self.resp_ip
        row["_orig_port"] = self.orig_port
        row["_resp_port"] = self.resp_port
        row["_proto"] = self.proto
        row["_duration_sec"] = duration
        return row


def _flow_key(pkt: dict):
    a = (pkt["src_ip"], pkt["sport"])
    b = (pkt["dst_ip"], pkt["dport"])
    return tuple(sorted([a, b])) + (pkt["proto"],)


def run_flow_table(packet_queue: queue.Queue, flow_queue: queue.Queue,
                    stop_event: threading.Event):
    """Corre en su propio hilo. Agrupa paquetes en flujos y, cuando uno
    se cierra por inactividad, calcula sus variables y lo manda a flow_queue."""
    flows: dict = {}
    last_check = time.time()

    while not stop_event.is_set():
        try:
            pkt = packet_queue.get(timeout=0.5)
            if _es_trafico_multicast_o_broadcast(pkt):
                continue
            key = _flow_key(pkt)
            if key in flows:
                flows[key].update(pkt)
            else:
                flows[key] = _FlowStats(pkt)
        except queue.Empty:
            pass

        now = time.time()
        if now - last_check >= CHECK_INTERVAL_SEC:
            last_check = now
            vencidos = [k for k, f in flows.items() if now - f.last_ts > FLOW_TIMEOUT_SEC]
            for k in vencidos:
                flow_queue.put(flows.pop(k).to_feature_row())