"""
Definición única de las variables (features) del modelo.
Tanto el entrenador como el detector en vivo importan esto,
para que nunca haya desajuste entre lo que se entrena y lo que se predice.
"""

# Variables elegidas con validación "dejar un archivo fuera" sobre CIC-DDoS2019.
# Ver experiments/ para el detalle de cómo se llegó a esta lista.
FEATURE_NAMES = [
    "ACK Flag Count",
    "URG Flag Count",
    "Bwd Packets/s",
    "Bwd Packet Length Max",
    "Fwd Packet Length Min",
    "Fwd Act Data Packets",
]

# Variables que se probaron y se descartaron por ser atajos de captura,
# no señales reales de comportamiento. Documentado para no repetir el error.
EXCLUDED_SHORTCUTS = [
    "Unnamed: 0", "Init Fwd Win Bytes", "Init Bwd Win Bytes",
    "Fwd Seg Size Min", "Protocol", "Src Port", "Dst Port",
]


def validate_feature_row(features: dict) -> list[str]:
    """Devuelve la lista de variables de FEATURE_NAMES que faltan en `features`."""
    return [f for f in FEATURE_NAMES if f not in features]