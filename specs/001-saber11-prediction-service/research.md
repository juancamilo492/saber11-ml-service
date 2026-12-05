# Research: Servicio de predicción de alto desempeño en Saber 11

**Feature**: `specs/001-saber11-prediction-service/spec.md` · **Fecha**: 2026-12-05

El Technical Context no dejó puntos `NEEDS CLARIFICATION`: el stack lo fija la
entrada del plan y el punto de partida (starter) ya trae `dvc.yaml`,
`params.yaml`, `config.py`, `schemas.py`, `Dockerfile`, `compose.yaml` y las
pruebas de contrato. Este documento registra las decisiones de diseño que
quedaban abiertas y cómo se concilian el starter, la especificación y la
constitución.

---

## R1. Ingesta desde Socrata (datos.gov.co)

- **Decision**: `build_query` devuelve parámetros SoQL
  `$select=<RAW_FEATURES + punt_global>`, `$where=periodo='20221'`,
  `$order=:id`, `$limit=<params.ingest.limit>`. `download_dataset` usa
  `httpx.get(..., timeout=TIMEOUT_SECONDS)` con hasta `RETRIES` intentos y
  espera creciente (backoff lineal o exponencial corto); envía
  `X-App-Token` solo si existe `SOCRATA_APP_TOKEN` en el entorno. Si la
  respuesta no trae filas, lanza un error explicativo. `validate` falla si
  faltan columnas de `RAW_FEATURES` o `punt_global`, o si hay menos de un
  mínimo de filas (constante de módulo, p. ej. 1 000).
- **Rationale**: `$order=:id` + `$limit` hace la consulta determinista y
  reproducible; seleccionar solo las 13 columnas evita descargar puntajes por
  área (principio V) e identificadores (principio IV).
- **Alternatives considered**: descargar el CSV completo (pesado, trae
  columnas prohibidas); `sodapy` (dependencia extra innecesaria, `httpx` ya
  está declarado).

## R2. Construcción de features (`build_features`)

- **Decision**: `build_features(df)` devuelve una **copia** del DataFrame
  (conserva columnas ajenas como `punt_global`, que `features.main()` usa
  después) con:
  - las 6 columnas de `CATEGORICAL_FEATURES` normalizadas con
    `_clean_category` (nulos/vacíos → `"Sin dato"`);
  - `estrato`: N si el valor es `"Estrato N"` con N en 1–6; **0** en cualquier
    otro caso (`"Sin Estrato"`, nulo, vacío, valor no previsto). La prueba
    `test_missing_category_is_handled` exige `estrato == 0` para un nulo.
  - `educacion_madre_nivel` / `educacion_padre_nivel`: `EDUCATION_LEVEL`;
    `"No sabe"`, nulos y valores no previstos → `NaN` (los imputa el
    Pipeline con la mediana).
  - `personas_hogar`: `HOUSEHOLD_SIZE`; no previsto/nulo → `NaN`.
  - `tiene_computador` / `tiene_internet`: 1 si el valor (limpio) es `"Si"`,
    0 en otro caso.
- **Rationale**: cumple las pruebas de `tests/test_features.py`, el
  diccionario de datos y los casos borde del spec ("Sin Estrato" → 0,
  "No sabe" → faltante). La misma función se usa en entrenamiento e
  inferencia (`api/model.py`), así que no hay divergencia.
- **Alternatives considered**: `NaN` para estrato faltante (contradice la
  prueba de contrato); codificar ordinales con `OrdinalEncoder` dentro del
  Pipeline (rompería el contrato `NUMERIC_FEATURES` de `config.py`).

## R3. Target (`build_target`)

- **Decision**: `(pd.to_numeric(df["punt_global"], errors="coerce") >= threshold).astype(int)`
  renombrada `alto_desempeno`. Las filas sin `punt_global` las elimina
  `features.main()` (ya resuelto).
- **Rationale**: comparación "mayor o igual" (300 → 1), como exige
  `test_target_threshold`; Socrata entrega números como texto.

## R4. Pipeline de scikit-learn y artefacto

- **Decision**: `build_pipeline(train_params)` →
  `Pipeline([("preprocess", ColumnTransformer([
  ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
  ("num", SimpleImputer(strategy="median"), NUMERIC_FEATURES)])),
  ("model", HistGradientBoostingClassifier(max_iter, learning_rate, max_leaf_nodes, l2_regularization, random_state))])`
  con los hiperparámetros leídos de `params.yaml → train`.
  El artefacto `models/model.joblib` es el dict que ya define
  `train.main()` (pipeline completo + metadatos).
- **Rationale**: `handle_unknown="ignore"` implementa FR-003a (categoría
  desconocida → vector de ceros, HTTP 200). `sparse_output=False` porque
  `HistGradientBoostingClassifier` no acepta matrices dispersas. Guardar el
  Pipeline completo evita reimplementar el preprocesamiento en la API.
- **Alternatives considered**: soporte categórico nativo de HGB
  (`categorical_features`), que no ignora categorías desconocidas igual de
  simple y se aparta del contrato del starter; regresión logística (menor AUC
  según `docs/architecture.md`).

## R5. Umbral de decisión en `params.yaml`

- **Decision**: añadir **una sola clave nueva**, `train.decision_threshold: 0.5`,
  sin modificar ninguna clave existente. `train.main()` la escribe en el
  artefacto (`decision_threshold`) en lugar del literal `0.5`;
  `evaluate.main()` ya la toma del artefacto para calcular las métricas.
  La API **no** lee el umbral del artefacto: aplica el de la configuración
  del servicio, `Settings.threshold` (variable de entorno
  `DECISION_THRESHOLD`, 0,5 por defecto, ya prevista en `config.py` y
  `.env.example`), que `api/main.py` pasa a `ModelService`. `api/model.py`
  es un archivo dado del starter y **no se modifica**. `GET /model` y cada
  predicción reportan el umbral **efectivamente aplicado** (el de
  `Settings`). Ninguna prueba de `tests/` exige otra fuente: `conftest.py`
  guarda 0,5 en el artefacto, igual que el valor por defecto de `Settings`.
- **Consecuencia**: hay dos declaraciones del mismo valor (0,5):
  `params.yaml → train.decision_threshold` (métricas del pipeline) y
  `DECISION_THRESHOLD` (servicio). Si se cambia una, se debe cambiar la
  otra; el README lo documenta.
- **Rationale**: la constitución (principio I) exige que todo umbral viva en
  `params.yaml` y FR-007 que esté "declarado en la configuración del
  proyecto". Hoy 0,5 está fijado en código (`train.py`) y en `Settings`. Una
  clave aditiva respeta el `params.yaml` existente (no cambia valores ni
  rompe `dvc.yaml`: la etapa `train` ya declara `params: [train]`).
- **Alternatives considered**: dejar 0,5 en código (viola el principio I);
  mover el umbral a otra sección (`prepare` ya tiene `threshold` = 300, lo
  que generaría confusión de nombres).

## R6. Métricas y línea base

- **Decision**: `compute_metrics` calcula con `sklearn.metrics`:
  `roc_auc`, `accuracy`, `precision`, `recall`, `f1` (con
  `zero_division=0`), `brier` (`brier_score_loss`), `baseline_accuracy`
  (proporción de la clase mayoritaria en `y_true`) y `confusion_matrix`
  `{tn, fp, fn, tp}` como enteros; flotantes redondeados a 4 decimales.
  `reports/metrics.md` se amplía con el umbral de decisión, la referencia de
  puntaje y una sección **Limitaciones** (sesgos socioeconómicos, error más
  costoso, uso no individual) para cumplir FR-007 y FR-015 "junto a las
  métricas".
- **Rationale**: SC-004 pide ROC-AUC ≥ 0,70 y superar la línea base; la línea
  base de clase mayoritaria tiene AUC 0,5 y accuracy ≈ 0,55.
- **Error más costoso (documentado)**: un **falso negativo** ("no alcanza" a
  quien sí alcanza) es el más dañino porque puede reforzar expectativas bajas
  sobre estudiantes de contextos desfavorecidos; por eso se reporta recall y
  se insiste en que la etiqueta no sirve para decisiones individuales.

## R7. Carga del modelo: fallar temprano

- **Decision**: el `lifespan` carga `ModelService` y **no captura** el fallo:
  si el archivo no existe, `ModelService` ya lanza `FileNotFoundError` con el
  mensaje "Ejecuta `uv run dvc repro` antes de iniciar la API"; si existe
  pero no se puede cargar (corrupto o sin la clave `pipeline`), la excepción
  se re-lanza como `RuntimeError` con un mensaje que también indica ejecutar
  `uv run dvc repro`. Uvicorn aborta el arranque ("Application startup
  failed") y el proceso termina con código distinto de 0. Mientras la app
  esté en ejecución, el modelo siempre está cargado: `GET /health` responde
  `status="ok"` y `model_loaded=true`; no hay respuestas 503 por modelo
  ausente.
- **Rationale**: decisión de la persona usuaria, alineada con el docstring de
  `api/main.py` ("si falta `models/model.joblib`, la app debe fallar temprano
  con un mensaje que diga cómo generarlo") y con el caso borde del spec
  actualizado. Un servicio que no puede predecir no debe parecer disponible.
- **Consecuencias**: el literal `"degraded"` de `HealthResponse` queda en
  `schemas.py` (no se modifica) pero no se usa. En Docker, la imagen ya no se
  construye sin el modelo (`COPY models/model.joblib`); si el archivo de la
  imagen fuera inválido, el contenedor terminaría y `compose ps` lo mostraría
  reiniciándose, con el mensaje en `docker compose logs api`.
- **Alternatives considered**: arrancar en modo degradado con `/health` 200 +
  `model_loaded=false` y `/predict` 503 (rechazada: oculta el fallo detrás
  de un contenedor "healthy").

## R8. Errores, privacidad y disclaimer

- **Decision**:
  - Validación: `StudentProfile` (ya en el starter, `extra="forbid"`,
    `Literal["Si","No"]`) → 422 automático de FastAPI para faltantes, extra,
    tipos inválidos, cuerpo vacío o JSON mal formado.
  - `ValueError`/`KeyError` en la inferencia → 422 con mensaje genérico, sin
    valores del perfil.
  - Ningún `logger` registra el payload; solo el log de acceso de uvicorn
    (método, ruta, código).
  - `DISCLAIMER` se reescribe para cumplir FR-008: *"Estimación estadística
    con fines educativos y de análisis agregado. No debe usarse para decidir
    admisiones, becas ni para etiquetar a personas."* (la prueba exige la
    palabra "educativos").
  - `probability` se redondea a 4 decimales; `label = "alto"` si
    `probability >= decision_threshold` (el redondeo se hace **después** de
    comparar para no alterar la etiqueta).
- **Rationale**: principios II y IV; FR-005, FR-006, FR-012.

## R9. Rendimiento (< 1 s)

- **Decision**: el modelo se carga una vez en el `lifespan`; cada predicción
  es un DataFrame de 1 fila → `build_features` → `predict_proba`
  (milisegundos). Endpoints `def` síncronos (FastAPI los corre en el
  threadpool). Sin trabajo adicional por solicitud (métricas leídas solo en
  `/model`).
- **Rationale**: SC-002 se mide con el servicio ya iniciado.

## R10. Versionado de artefactos (git vs DVC)

- **Decision**: se mantiene el `.gitignore` del starter sin cambios:
  `models/model.joblib` **se versiona en git** (excepción `!models/model.joblib`)
  junto con `dvc.lock`, `reports/metrics.json` y `reports/metrics.md`. El
  modelo sigue siendo la salida de la etapa `train` (`cache: false`); solo se
  commitea después de regenerarlo con `uv run dvc repro`, y nunca se edita a
  mano ni se copia de otra fuente. Datos crudos y procesados siguen fuera de
  git.
- **Rationale**: el facilitador versiona el modelo a propósito para el
  despliegue de un clic (comentario en `.gitignore`). La constitución v1.1.0
  (principio I) documenta esta como la **única** excepción a "artefactos de
  modelo fuera de git".
- **Alternatives considered**: sacar el modelo de git y depender solo de
  `dvc repro` (rompe el despliegue de un clic del taller); remoto DVC
  (requiere credenciales; fuera de alcance).

## R11. Docker Compose en WSL

- **Decision**: reutilizar `Dockerfile` (multi-etapa, `uv sync --frozen
  --no-dev`, usuario `appuser` UID 10001, `HEALTHCHECK`) y `compose.yaml`
  del starter sin cambios funcionales. Requisito previo: haber corrido
  `uv run dvc repro` para que existan `models/model.joblib` y
  `reports/metrics.json`, que la imagen copia. `.dockerignore` ya excluye
  `.env`, `data`, `tests` y `notebooks`.
- **Rationale**: cumple FR-013 y US3 (sin root, sin secretos, un comando).
