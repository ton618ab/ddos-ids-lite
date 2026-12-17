import queue
import threading
from scapy.all import sniff, IP, TCP, UDP


def _parse_packet(pkt):
    if IP not in pkt:
        return None
    ip = pkt[IP]

    if TCP in pkt:
        proto, l4 = 6, pkt[TCP]
        ack = 1 if l4.flags & 0x10 else 0
        urg = 1 if l4.flags & 0x20 else 0
    elif UDP in pkt:
        proto, l4 = 17, pkt[UDP]
        ack, urg = 0, 0
    else:
        return None

    return {
        "ts": float(pkt.time),
        "src_ip": ip.src, "dst_ip": ip.dst,
        "sport": int(l4.sport), "dport": int(l4.dport),
        "proto": proto,
        "payload_len": len(bytes(l4.payload)),
        "ack": ack, "urg": urg,
    }


def start_capture(packet_queue: queue.Queue, stop_event: threading.Event,
                   iface: str | None = None, bpf_filter: str = "tcp or udp"):
    """Corre en su propio hilo. Pone cada paquete parseado en packet_queue."""

    def _on_packet(pkt):
        parsed = _parse_packet(pkt)
        if parsed is not None:
            packet_queue.put(parsed)

    sniff(iface=iface, filter=bpf_filter, prn=_on_packet, store=False,
          stop_filter=lambda _: stop_event.is_set())