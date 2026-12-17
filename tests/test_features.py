from ids.detector.windowing import _FlowStats
from ids.common.features import FEATURE_NAMES


def _pkt(src_ip, sport, dst_ip, dport, proto, payload_len, ts, ack=0, urg=0):
    return {
        "ts": ts, "src_ip": src_ip, "dst_ip": dst_ip,
        "sport": sport, "dport": dport, "proto": proto,
        "payload_len": payload_len, "ack": ack, "urg": urg,
    }


def test_flujo_simple_tiene_todas_las_variables():
    pkt1 = _pkt("10.0.0.1", 1234, "10.0.0.2", 80, 6, 100, ts=0.0, ack=1)
    flow = _FlowStats(pkt1)
    row = flow.to_feature_row()

    for f in FEATURE_NAMES:
        assert f in row, f"Falta la variable {f}"


def test_ack_count_suma_correctamente():
    pkt1 = _pkt("10.0.0.1", 1234, "10.0.0.2", 80, 6, 100, ts=0.0, ack=1)
    pkt2 = _pkt("10.0.0.2", 80, "10.0.0.1", 1234, 6, 200, ts=0.1, ack=1)
    pkt3 = _pkt("10.0.0.1", 1234, "10.0.0.2", 80, 6, 50, ts=0.2, ack=0)

    flow = _FlowStats(pkt1)
    flow.update(pkt2)
    flow.update(pkt3)
    row = flow.to_feature_row()

    assert row["ACK Flag Count"] == 2


def test_direccion_forward_vs_backward():
    pkt1 = _pkt("10.0.0.1", 1234, "10.0.0.2", 80, 6, 100, ts=0.0)
    pkt2 = _pkt("10.0.0.2", 80, "10.0.0.1", 1234, 6, 300, ts=0.1)  # respuesta

    flow = _FlowStats(pkt1)
    flow.update(pkt2)
    row = flow.to_feature_row()

    assert row["Fwd Packet Length Min"] == 100
    assert row["Bwd Packet Length Max"] == 300


def test_bwd_packets_por_segundo():
    pkt1 = _pkt("10.0.0.1", 1234, "10.0.0.2", 80, 6, 100, ts=0.0)
    pkt2 = _pkt("10.0.0.2", 80, "10.0.0.1", 1234, 6, 100, ts=1.0)
    pkt3 = _pkt("10.0.0.2", 80, "10.0.0.1", 1234, 6, 100, ts=2.0)

    flow = _FlowStats(pkt1)
    flow.update(pkt2)
    flow.update(pkt3)
    row = flow.to_feature_row()

    # 2 paquetes de respuesta en ~2 segundos de duración
    assert 0.9 < row["Bwd Packets/s"] < 1.1