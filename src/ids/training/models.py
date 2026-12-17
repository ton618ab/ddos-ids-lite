from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression


def get_model(model_type: str, cfg: dict, random_state: int):
    if model_type == "rf":
        rf_cfg = cfg.get("rf", {})
        return RandomForestClassifier(
            n_estimators=rf_cfg.get("n_estimators", 150),
            max_depth=rf_cfg.get("max_depth", 12),
            class_weight="balanced",
            n_jobs=-1,
            random_state=random_state,
        )
    if model_type == "lr":
        return LogisticRegression(
            max_iter=500, class_weight="balanced", random_state=random_state
        )
    raise ValueError(f"model_type '{model_type}' no soportado")