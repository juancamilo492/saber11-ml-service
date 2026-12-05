# Data Model: Servicio de predicción de alto desempeño en Saber 11

Fuente de verdad de nombres de columnas: `src/saber11_ml_service/config.py`
(`RAW_FEATURES`, `CATEGORICAL_FEATURES`, `NUMERIC_FEATURES`,
`FEATURE_COLUMNS`). Valores observados: `docs/data_dictionary.md`.

## 1. Registro crudo (`data/raw/saber11_20221.csv`)

Salida de la etapa `ingest`. Una fila por estudiante del corte `20221`.

| Campo | Tipo | Notas |
|---|---|---|
| 12 campos de `RAW_FEATURES` | texto (puede ser nulo) | Ver §2 |
| `punt_global` | texto numérico (92–476) | Solo para el target |

Validación (`dataset.validate`): están las 13 columnas y hay al menos el
mínimo de filas. **Nunca** incluye `punt_matematicas`, `punt_lectura_critica`,
`punt_c_naturales`, `punt_sociales_ciudadanas`, `punt_ingles`, identificadores
ni `periodo`.

## 2. Perfil del estudiante (`StudentProfile`, entrada de `POST /predict`)

Definido en `src/saber11_ml_service/api/schemas.py` (starter, no cambia).
`extra="forbid"`: todos requeridos, campos extra → 422.

| Campo | Tipo API | Restricción | Transformación |
|---|---|---|---|
| `cole_area_ubicacion` | `str` | libre | categórica limpia |
| `cole_calendario` | `str` | libre | categórica limpia |
| `cole_caracter` | `str` | libre | categórica limpia |
| `cole_jornada` | `str` | libre | categórica limpia |
| `cole_naturaleza` | `str` | libre | categórica limpia |
| `estu_genero` | `str` | libre | categórica limpia |
| `fami_educacionmadre` | `str` | libre | → `educacion_madre_nivel` |
| `fami_educacionpadre` | `str` | libre | → `educacion_padre_nivel` |
| `fami_estratovivienda` | `str` | libre | → `estrato` |
| `fami_personashogar` | `str` | libre | → `personas_hogar` |
| `fami_tienecomputador` | `Literal["Si","No"]` | otro valor → 422 | → `tiene_computador` |
| `fami_tieneinternet` | `Literal["Si","No"]` | otro valor → 422 | → `tiene_internet` |

Reglas:
- Un número donde se espera texto → 422 (tipos estrictos de Pydantic para
  `str` no convierten `int`).
- Texto vacío en un campo libre → `"Sin dato"` (HTTP 200).
- Texto no previsto en un campo libre → HTTP 200; el modelo lo ignora.
- El perfil es efímero: no se persiste ni se registra.

## 3. Features del modelo (`build_features` → `FEATURE_COLUMNS`)

Orden estable: `CATEGORICAL_FEATURES + NUMERIC_FEATURES`.

| Feature | Origen | Regla | Faltante / no previsto |
|---|---|---|---|
| `cole_area_ubicacion` … `estu_genero` (6) | mismo nombre | `_clean_category` (strip) | `"Sin dato"`; desconocida → OneHot ignora |
| `estrato` | `fami_estratovivienda` | `"Estrato N"` (N 1–6) → N | `"Sin Estrato"`, nulo u otro → 0 |
| `educacion_madre_nivel` | `fami_educacionmadre` | `EDUCATION_LEVEL` (0–8) | `"No sabe"`, nulo u otro → `NaN` → mediana |
| `educacion_padre_nivel` | `fami_educacionpadre` | `EDUCATION_LEVEL` (0–8) | ídem |
| `personas_hogar` | `fami_personashogar` | `HOUSEHOLD_SIZE` (punto medio) | `NaN` → mediana |
| `tiene_computador` | `fami_tienecomputador` | `"Si"` → 1 | otro → 0 |
| `tiene_internet` | `fami_tieneinternet` | `"Si"` → 1 | otro → 0 |

Invariante (principio V): ninguna feature deriva de `punt_*`.

## 4. Target

| Campo | Regla |
|---|---|
| `alto_desempeno` | `1` si `punt_global >= params.prepare.threshold` (300), si no `0` |

Particiones (`data/processed/{train,test}.parquet`): `FEATURE_COLUMNS +
alto_desempeno + punt_global`, split 80/20 estratificado con
`params.prepare.random_state`. `punt_global` viaja en el parquet solo para
auditoría; **no** entra a `X`.

## 5. Artefacto de modelo (`models/model.joblib`)

Dict serializado con `joblib` (contrato en `contracts/artifacts.md`):

| Clave | Tipo | Origen |
|---|---|---|
| `pipeline` | `sklearn.pipeline.Pipeline` | `build_pipeline` + `fit` |
| `features` | `list[str]` | `FEATURE_COLUMNS` |
| `target` | `str` | `"alto_desempeno"` |
| `positive_score` | `float` | `params.prepare.threshold` (300) |
| `decision_threshold` | `float` | `params.train.decision_threshold` (0,5) |
| `version` | `str` | `"1.0.0"` |
| `trained_at` | `str` ISO-8601 UTC | reloj al entrenar |
| `training_rows` | `int` | `len(X_train)` |
| `params` | `dict` | `params.train` |

Ciclo de vida: generado por `dvc repro train` → versionado en git (excepción
del principio I, constitución v1.1.0) → cargado una vez por la API
(`lifespan`) → solo lectura. Si falta o no se puede cargar, la API **no
arranca** y el error indica ejecutar `uv run dvc repro`; por tanto, con la
API en ejecución el modelo siempre está cargado (`status="ok"`).

## 6. Métricas (`reports/metrics.json`)

| Campo | Tipo |
|---|---|
| `model_version`, `trained_at` | `str` |
| `n_train`, `n_test` | `int` |
| `positive_rate`, `threshold_score`, `decision_threshold` | `float` |
| `roc_auc`, `accuracy`, `precision`, `recall`, `f1`, `brier`, `baseline_accuracy` | `float` (4 decimales) |
| `confusion_matrix` | `{tn, fp, fn, tp}: int` |

Criterio de aceptación: `roc_auc >= 0.70` y `accuracy > baseline_accuracy`.
Un `roc_auc` sospechosamente alto (p. ej. > 0,95) dispara revisión de fuga.

## 7. Predicción (`PredictionResponse`, salida de `POST /predict`)

| Campo | Tipo | Regla |
|---|---|---|
| `prediction` | `int` (0/1) | `1` si `probability >= decision_threshold` |
| `label` | `"alto"` \| `"no_alto"` | coherente con `prediction` |
| `probability` | `float` [0, 1] | `predict_proba[:,1]`, redondeada a 4 decimales tras comparar |
| `decision_threshold` | `float` | umbral aplicado |
| `score_reference` | `float` | 300 |
| `model_version` | `str` | versión del artefacto/servicio |
| `disclaimer` | `str` | texto fijo FR-008 |

Efímera: no se almacena.
