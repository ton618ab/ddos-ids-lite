import os
import pickle
import sklearn
import numpy
from datetime import datetime

from .features import FEATURE_NAMES


def save_bundle(path: str, pipeline, label_encoder, median, metrics: dict, model_type: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    payload = {
        "pipeline": pipeline,
        "label_encoder": label_encoder,
        "median": median,                 # para rellenar huecos igual que en entrenamiento
        "feature_names": FEATURE_NAMES,   # congelado en el momento de guardar
        "model_type": model_type,
        "metrics": metrics,
        "trained_at": datetime.now().isoformat(),
        "sklearn_version": sklearn.__version__,
        "numpy_version": numpy.__version__,
    }
    with open(path, "wb") as f:
        pickle.dump(payload, f)
    size_mb = os.path.getsize(path) / 1024 / 1024
    print(f"Modelo guardado en {path} ({size_mb:.2f} MB)")
    return payload


def load_bundle(path: str) -> dict:
    with open(path, "rb") as f:
        b = pickle.load(f)

    if b["sklearn_version"] != sklearn.__version__:
        print(f"[AVISO] El modelo se entrenó con sklearn {b['sklearn_version']}, "
              f"tienes {sklearn.__version__}. Puede fallar o comportarse distinto.")

    if b["feature_names"] != FEATURE_NAMES:
        raise ValueError(
            "El modelo cargado espera variables distintas a las de common/features.py.\n"
            f"  Modelo espera : {b['feature_names']}\n"
            f"  features.py   : {FEATURE_NAMES}\n"
            "Reentrena el modelo o actualiza features.py."
        )
    return b