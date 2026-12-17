import argparse

from ..common.config import load_config
from ..common.bundle import save_bundle
from ..common.features import FEATURE_NAMES
from .data import load_dataset
from .models import get_model
from .evaluate import evaluate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/train.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    print(f"Variables usadas ({len(FEATURE_NAMES)}): {FEATURE_NAMES}")

    train_df, test_df, median = load_dataset(cfg["dataset_path"])
    print(f"Entrenamiento: {len(train_df):,} filas | Prueba: {len(test_df):,} filas")

    model = get_model(cfg["model_type"], cfg, cfg["random_state"])
    model.fit(train_df[FEATURE_NAMES], train_df["y"])

    metrics, por_familia = evaluate(model, test_df, FEATURE_NAMES)
    print(f"\nF1 {metrics['f1']:.4f} | recall {metrics['recall']:.4f} "
          f"| precision {metrics['precision']:.4f}")
    print(f"Falsas alarmas: {metrics['false_alarm_rate']:.2%}")
    print(f"Recall medio por familia: {metrics['recall_medio_por_familia']:.3f}")
    print(por_familia.sort_values("detectado"))

    save_bundle(
        cfg["output_path"], model, label_encoder=None, median=median,
        metrics=metrics, model_type=cfg["model_type"],
    )


if __name__ == "__main__":
    main()