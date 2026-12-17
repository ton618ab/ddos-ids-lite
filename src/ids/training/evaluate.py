from sklearn.metrics import f1_score, recall_score, precision_score


def evaluate(model, test_df, feature_names: list[str]) -> dict:
    y_true = test_df["y"].values
    y_pred = model.predict(test_df[feature_names])

    is_attack = y_true == 1
    por_familia = (
        test_df[is_attack]
        .assign(det=y_pred[is_attack])
        .groupby("familia")["det"]
        .agg(detectado="mean", flujos="size")
        .round(4)
    )

    metrics = {
        "f1": float(f1_score(y_true, y_pred)),
        "recall": float(recall_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred)),
        "false_alarm_rate": float(y_pred[~is_attack].mean()),
        "recall_medio_por_familia": float(por_familia["detectado"].mean()),
        "detalle_por_familia": por_familia.to_dict(orient="index"),
    }
    return metrics, por_familia