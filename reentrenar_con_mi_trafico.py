import pandas as pd
from pathlib import Path

from ids.common.features import FEATURE_NAMES

LOG_PATH = Path("logs/predicciones.csv")
DATASET_PATH = Path("data/cicddos2019_unido.parquet")
SALIDA = Path("data/cicddos2019_mas_mi_trafico.parquet")

COLS_FINALES = FEATURE_NAMES + ["familia", "y", "split", "archivo", "Label"]

mio = pd.read_csv(LOG_PATH)
print(f"Flujos propios cargados: {len(mio)}")

faltan = [f for f in FEATURE_NAMES if f not in mio.columns]
if faltan:
    raise SystemExit(f"Al log le faltan columnas: {faltan}. "
                      f"Asegurate de usar el logger.py actualizado.")

mio_feats = mio[FEATURE_NAMES].copy()
mio_feats["familia"] = "Benign_casa"
mio_feats["y"] = 0
mio_feats["split"] = "training"
mio_feats["archivo"] = "mi_trafico_casa"
mio_feats["Label"] = "Benign"
mio_feats = mio_feats[COLS_FINALES]

df = pd.read_parquet(DATASET_PATH)
df_recortado = df[COLS_FINALES].copy()

combinado = pd.concat([df_recortado, mio_feats], ignore_index=True)
combinado.to_parquet(SALIDA, index=False)

print(f"Dataset original: {len(df_recortado):,} filas")
print(f"Dataset combinado: {len(combinado):,} filas")
print(f"Flujos propios agregados (Benign_casa): {(combinado['familia']=='Benign_casa').sum():,}")
print(f"Guardado en: {SALIDA}")