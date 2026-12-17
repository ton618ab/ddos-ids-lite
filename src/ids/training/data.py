import numpy as np
import pandas as pd

from ..common.features import FEATURE_NAMES

META_COLS = {"Label", "archivo", "split", "familia", "y"}


def load_dataset(path: str):
    df = pd.read_parquet(path)

    missing = [f for f in FEATURE_NAMES if f not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas en el dataset: {missing}")

    df[FEATURE_NAMES] = (
        df[FEATURE_NAMES]
        .astype(np.float32)
        .replace([np.inf, -np.inf], np.nan)
    )

    train_df = df[df["split"] == "training"].copy()
    test_df = df[df["split"] == "testing"].copy()

    median = train_df[FEATURE_NAMES].median()
    train_df[FEATURE_NAMES] = train_df[FEATURE_NAMES].fillna(median)
    test_df[FEATURE_NAMES] = test_df[FEATURE_NAMES].fillna(median)

    return train_df, test_df, median