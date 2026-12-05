"""Entrenamiento del clasificador y persistencia del artefacto.  ← TODO del equipo.

La etapa de DVC `train` ejecuta `python -m saber11_ml_service.modeling.train`.

Contrato:
- `build_pipeline(params)` devuelve un Pipeline de scikit-learn con:
  * OneHotEncoder para CATEGORICAL_FEATURES,
  * SimpleImputer(strategy="median") para NUMERIC_FEATURES,
  * HistGradientBoostingClassifier.
- `main()` ya está resuelto: entrena y guarda en `models/model.joblib` un dict
  con `pipeline`, `features`, `target`, `positive_score`, `decision_threshold`,
  `version`, `trained_at` y `training_rows`.

Importante: guarda el Pipeline COMPLETO. La API no debe reimplementar la
limpieza ni la codificación.
"""

from __future__ import annotations

from datetime import UTC, datetime

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from saber11_ml_service.config import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    MODEL_PATH,
    NUMERIC_FEATURES,
    TARGET_NAME,
    TRAIN_PATH,
    load_params,
)


def build_pipeline(train_params: dict) -> Pipeline:
    """Construye el pipeline de preprocesamiento + clasificador."""
    preprocess = ColumnTransformer(
        [
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
            ("num", SimpleImputer(strategy="median"), NUMERIC_FEATURES),
        ]
    )
    # `decision_threshold` vive en la misma sección pero no es hiperparámetro.
    model = HistGradientBoostingClassifier(
        max_iter=int(train_params["max_iter"]),
        learning_rate=float(train_params["learning_rate"]),
        max_leaf_nodes=int(train_params["max_leaf_nodes"]),
        l2_regularization=float(train_params["l2_regularization"]),
        random_state=int(train_params["random_state"]),
    )
    return Pipeline([("preprocess", preprocess), ("model", model)])


def main() -> None:
    params = load_params()
    train = pd.read_parquet(TRAIN_PATH)
    X = train[FEATURE_COLUMNS]
    y = train[TARGET_NAME]

    pipeline = build_pipeline(params["train"])
    pipeline.fit(X, y)

    artifact = {
        "pipeline": pipeline,
        "features": FEATURE_COLUMNS,
        "target": TARGET_NAME,
        "positive_score": float(params["prepare"]["threshold"]),
        "decision_threshold": float(params["train"]["decision_threshold"]),
        "version": "1.0.0",
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "training_rows": len(X),
        "params": params["train"],
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)
    print(f"OK train: {len(X):,} filas -> {MODEL_PATH} ({MODEL_PATH.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
