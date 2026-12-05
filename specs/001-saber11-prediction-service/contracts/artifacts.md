# Contrato de artefactos del pipeline

Interfaces internas entre etapas DVC y la API. `dvc.yaml` y `params.yaml` del
starter las orquestan; ver `data-model.md` para los campos.

## Funciones públicas (las prueban `tests/`)

| Módulo | Función | Contrato |
|---|---|---|
| `dataset.py` | `build_query(params) -> dict[str, str]` | SoQL: `$select` (RAW_FEATURES + `punt_global`), `$where` (`periodo`), `$order=:id`, `$limit` |
| `dataset.py` | `download_dataset(params) -> DataFrame` | httpx, reintentos, `X-App-Token` opcional; error si 0 filas |
| `dataset.py` | `validate(df) -> None` | error claro si faltan columnas o hay pocas filas |
| `features.py` | `build_features(df) -> DataFrame` | copia de `df` + categóricas limpias + `NUMERIC_FEATURES` (ver `data-model.md` §3) |
| `features.py` | `build_target(df, threshold) -> Series` | `alto_desempeno` = `punt_global >= threshold` como 0/1 |
| `modeling/train.py` | `build_pipeline(train_params) -> Pipeline` | `ColumnTransformer(OneHotEncoder(handle_unknown="ignore", sparse_output=False), SimpleImputer("median"))` + `HistGradientBoostingClassifier` sin ajustar; acepta `X[FEATURE_COLUMNS]` |
| `modeling/evaluate.py` | `compute_metrics(y_true, probabilities, decision_threshold) -> dict` | claves `roc_auc, accuracy, precision, recall, f1, brier, baseline_accuracy, confusion_matrix{tn,fp,fn,tp}` |

## `models/model.joblib`

- Dict con `pipeline, features, target, positive_score, decision_threshold,
  version, trained_at, training_rows, params` (ver `data-model.md` §5).
- `pipeline.predict_proba(build_features(df)[features])[:, 1]` es la única
  forma de inferir; la API no reimplementa limpieza ni codificación.
- Salida DVC (`cache: false`) con su hash en `dvc.lock`, y **versionado en
  git** como única excepción del principio I (constitución v1.1.0). Solo se
  commitea tras regenerarlo con `uv run dvc repro`.
- Si falta o no se puede cargar, la API no arranca: error con la instrucción
  `uv run dvc repro`.

## `reports/metrics.json` y `reports/metrics.md`

- JSON con las claves de `data-model.md` §6; DVC lo declara como `metrics`.
- `metrics.md`: tabla de métricas + línea base, umbral de decisión, referencia
  de puntaje (300) y sección **Limitaciones** (FR-015).

## Parámetros (`params.yaml`)

Claves existentes: sin cambios. Clave añadida: `train.decision_threshold: 0.5`
(ver `research.md` R5).
