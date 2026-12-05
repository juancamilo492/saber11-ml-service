---

description: "Lista de tareas del servicio de predicción Saber 11"
---

# Tasks: Servicio de predicción de alto desempeño en Saber 11

**Input**: documentos de diseño en `specs/001-saber11-prediction-service/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`,
`contracts/openapi.yaml`, `contracts/artifacts.md`, `quickstart.md`,
constitución v1.1.0 (`.specify/memory/constitution.md`)

**Tests**: las pruebas de contrato **ya existen** en `tests/` y NO se
modifican (principio III, `CLAUDE.md`). No hay tareas para escribir pruebas:
cada fase se cierra ejecutando las pruebas existentes, `dvc repro` o `curl`.

**Organization**: las fases siguen la guía del taller
(`docs/guia_estudiante.md` §3–§7). Las fases 1 y 2 son fundacionales (sin
datos ni modelo no hay historia de usuario que probar); la fase 3 entrega US1
(P1) y US2 (P2); la fase 4 entrega US3 (P3); la fase 5 es el cierre.

| Fase | Guía | Historias | Verificación de cierre |
|---|---|---|---|
| 1. Datos y DVC | §3 | fundacional | `uv run pytest tests/test_features.py` + `uv run dvc repro ingest prepare` |
| 2. Modelo y métricas | §4 | fundacional | `uv run dvc repro train evaluate` + `reports/metrics.json` |
| 3. API | §5 | US1, US2 | `uv run pytest` + `curl` local a `/health` y `/predict` |
| 4. Docker y HTTP 200 | §6 | US3 | `docker compose up --build -d` + `curl` → `200` |
| 5. Documentación y cierre | §7 | transversal | `uv run dvc status` + `uv run pytest` + `curl` final |

## Format: `[ID] [P?] [Story] Description`

- **[P]**: se puede hacer en paralelo (archivo distinto, sin dependencias pendientes)
- **[Story]**: historia de usuario que atiende (US1, US2, US3)
- Todos los comandos de Python, pytest y DVC se ejecutan con `uv run` (nunca `pip`).

## Reglas que aplican a todas las fases

- No modificar nada en `tests/`, `dvc.yaml`, `config.py`, `schemas.py`,
  `api/model.py`, `Dockerfile` ni `compose.yaml` (plan.md, Project Structure).
- Nunca usar `punt_global` ni `punt_*` como entrada del modelo (principio V).
- Al cerrar cada fase: `uv run pytest` en lo que aplique, `git status` para
  excluir `data/`, `.env`, cachés y otros artefactos, y un commit pequeño en
  español. `models/model.joblib` solo se commitea tras regenerarlo con
  `uv run dvc repro` (excepción del principio I).

---

## Fase 1: Datos y DVC (`dataset.py`, `features.py`) — fundacional

**Purpose**: ingesta reproducible del corte 20221 y features/target que
consumen el entrenamiento y la API.

**⚠️ CRITICAL**: el entrenamiento (fase 2) y la API (fase 3, vía
`api/model.py` y `tests/conftest.py`) dependen de `build_features`.

### Preparación

- [X] T001 Ejecutar `uv sync` y `uv run pytest` en la raíz del repo; registrar en este archivo que las pruebas fallan con `NotImplementedError` (punto de partida rojo esperado) y confirmar que `.dvc/` existe (DVC ya inicializado)
  - Registro: `uv run pytest` → 5 failed (`test_features.py`) y 6 errors (`test_api.py`), todos por `NotImplementedError`. `.dvc/` existe.

### Features y target (`src/saber11_ml_service/features.py`)

- [X] T002 [P] Implementar `build_features(df)` en `src/saber11_ml_service/features.py`: devolver una copia de `df` (conservando columnas ajenas como `punt_global`) con las 6 `CATEGORICAL_FEATURES` limpiadas con `_clean_category` y las 6 `NUMERIC_FEATURES` derivadas según `data-model.md` §3 (`Features.estrato`, `Features.educacion_madre_nivel`, `Features.educacion_padre_nivel`, `Features.personas_hogar`, `Features.tiene_computador`, `Features.tiene_internet`) y `research.md` R2; si falta una columna de `RAW_FEATURES` en `df`, tratarla como nula
- [X] T003 [P] Implementar `build_target(df, threshold)` en `src/saber11_ml_service/features.py` según `data-model.md` §4 (`Target.alto_desempeno`) y `research.md` R3: `pd.to_numeric(df["punt_global"], errors="coerce") >= threshold` como `int`, Serie con nombre `alto_desempeno`
- [X] T004 Ejecutar `uv run pytest tests/test_features.py` y dejarlo en verde sin tocar `tests/` (depende de T002 y T003)

### Ingesta (`src/saber11_ml_service/dataset.py`)

- [X] T005 [P] Implementar `build_query(params)` en `src/saber11_ml_service/dataset.py` según `contracts/artifacts.md` y `research.md` R1: `$select` = `RAW_FEATURES` + `TARGET_COLUMN` (de `config.py`), `$where=periodo='<params["periodo"]>'`, `$order=:id`, `$limit=<params["limit"]>`; nunca seleccionar `punt_*` por área ni identificadores (`data-model.md` §1)
- [X] T006 Implementar `download_dataset(params)` en `src/saber11_ml_service/dataset.py` según `research.md` R1: `httpx.get(params["source"], params=build_query(params), timeout=TIMEOUT_SECONDS)`, hasta `RETRIES` intentos con espera creciente, cabecera `X-App-Token` solo si existe `SOCRATA_APP_TOKEN` en el entorno (sin imprimir el token), `RuntimeError` explicativo si la respuesta trae 0 filas; devuelve `pd.DataFrame` (depende de T005)
- [X] T007 Implementar `validate(df)` en `src/saber11_ml_service/dataset.py`: `ValueError` con la lista de columnas faltantes si no están las 13 columnas de `data-model.md` §1 (`RAW_FEATURES` + `punt_global`) y `ValueError` si hay menos filas que una constante de módulo `MIN_ROWS = 1_000`

### Verificación de la fase 1

- [X] T008 Ejecutar `uv run dvc repro ingest prepare` y comprobar: salida `OK ingest: ~20,049 filas` y `OK prepare: train=~16,039 test=~4,010 positivos_train=~45%`; existen `dvc.lock`, `data/processed/train.parquet` y `data/processed/test.parquet`; el target tiene ambas clases. Si la descarga falla, copiar el CSV de respaldo del facilitador a `data/raw/saber11_20221.csv` y ejecutar `uv run dvc repro prepare`. Pegar aquí la salida como evidencia
- [X] T009 Verificar que no hay fuga: `uv run python -c "from saber11_ml_service.config import FEATURE_COLUMNS; print(FEATURE_COLUMNS)"` no lista ningún `punt_*`; revisar `git status` (no deben aparecer `data/raw/*` ni `data/processed/*`) y hacer commit `feat: implementa ingesta y features (fase de datos)` con `src/saber11_ml_service/dataset.py`, `src/saber11_ml_service/features.py` y `dvc.lock`

**Checkpoint DATA ✅**: `uv run pytest tests/test_features.py` verde y `uv run dvc repro ingest prepare` termina con `OK prepare`.

---

## Fase 2: Modelo y métricas (`train.py`, `evaluate.py`) — fundacional

**Purpose**: Pipeline completo de scikit-learn en `models/model.joblib` y
métricas con línea base en `reports/metrics.{json,md}`.

**⚠️ CRITICAL**: `tests/conftest.py` usa `build_pipeline`, así que las
pruebas de API (fase 3) no pueden pasar sin esta fase.

- [X] T010 Añadir la clave `decision_threshold: 0.5` a la sección `train` de `params.yaml` sin modificar ninguna clave existente (`research.md` R5)
- [X] T011 Implementar `build_pipeline(train_params)` en `src/saber11_ml_service/modeling/train.py` según `research.md` R4 y `contracts/artifacts.md`: `Pipeline([("preprocess", ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES), ("num", SimpleImputer(strategy="median"), NUMERIC_FEATURES)])), ("model", HistGradientBoostingClassifier(...))])` con `max_iter`, `learning_rate`, `max_leaf_nodes`, `l2_regularization` y `random_state` leídos de `train_params` (ignorar `decision_threshold`, que no es hiperparámetro)
- [X] T012 En `main()` de `src/saber11_ml_service/modeling/train.py`, reemplazar el literal `0.5` por `float(params["train"]["decision_threshold"])` para la clave `Artefacto.decision_threshold` de `data-model.md` §5 (depende de T010)
- [X] T013 [P] Implementar `compute_metrics(y_true, probabilities, decision_threshold)` en `src/saber11_ml_service/modeling/evaluate.py` según `data-model.md` §6 (`Métricas.roc_auc`, `Métricas.accuracy`, `Métricas.precision`, `Métricas.recall`, `Métricas.f1`, `Métricas.brier`, `Métricas.baseline_accuracy`, `Métricas.confusion_matrix`) y `research.md` R6: predicción = `probabilities >= decision_threshold`; `precision`/`recall`/`f1` con `zero_division=0`; `baseline_accuracy` = proporción de la clase mayoritaria de `y_true`; flotantes con `round(float(x), 4)` y la matriz `{tn, fp, fn, tp}` como `int` nativos (serializables a JSON)
- [X] T014 Ampliar la plantilla de `reports/metrics.md` en `main()` de `src/saber11_ml_service/modeling/evaluate.py` (FR-007, FR-015, `research.md` R6): añadir el umbral de decisión, la referencia de puntaje (300) y una sección **Limitaciones** (sesgo por variables socioeconómicas; el falso negativo es el error más costoso; uso solo educativo y agregado, no para decisiones individuales); no cambiar las claves de `reports/metrics.json` (depende de T013)

### Verificación de la fase 2

- [X] T015 Ejecutar `uv run dvc repro train evaluate` y `cat reports/metrics.json`; comprobar `roc_auc >= 0.70`, `accuracy > baseline_accuracy`, `decision_threshold == 0.5` y `threshold_score == 300`, y que `reports/metrics.md` tiene la sección Limitaciones. Si `roc_auc > 0.95`, detenerse y revisar fuga (principio V). Pegar aquí el `roc_auc` y la `baseline_accuracy` como evidencia (principio VI)
- [X] T016 Ejecutar `uv run pytest tests/test_features.py` (debe seguir verde); revisar `git status` y hacer commit `feat: implementa pipeline de entrenamiento y métricas` con `params.yaml`, `src/saber11_ml_service/modeling/train.py`, `src/saber11_ml_service/modeling/evaluate.py`, `dvc.lock`, `models/model.joblib` (regenerado por `dvc repro`), `reports/metrics.json` y `reports/metrics.md`

**Checkpoint MODEL ✅**: `uv run dvc repro train evaluate` termina con `OK evaluate: ROC-AUC=0.8x` y `models/model.joblib` existe.

---

## Fase 3: API (`api/main.py`) — US1 (P1) y US2 (P2) 🎯 MVP

**Goal**: `POST /predict` devuelve probabilidad, etiqueta, umbral, referencia,
versión y disclaimer (US1); `GET /health` y `GET /model` exponen estado y
metadatos auditables (US2); `GET /` sirve la demo.

**Independent Test**: `uv run pytest tests/test_api.py` en verde y, con
Uvicorn local, `/health` y `/predict` responden 200.

### Base común de la API

- [X] T017 [US1] Reescribir la constante `DISCLAIMER` en `src/saber11_ml_service/api/main.py` con el texto de FR-008 / `research.md` R8: "Estimación estadística con fines educativos y de análisis agregado. No debe usarse para decidir admisiones, becas ni para etiquetar a personas." (`data-model.md` §7 `PredictionResponse.disclaimer`)
- [X] T018 [US1] Implementar el `lifespan` en `src/saber11_ml_service/api/main.py` según `research.md` R5 y R7: crear `ModelService(app_settings.model_path, app_settings.threshold)` (umbral de la configuración, `DECISION_THRESHOLD`, 0.5 por defecto; `api/model.py` no se modifica y el `decision_threshold` guardado en el artefacto no se usa en la API); dejar propagar `FileNotFoundError`; envolver cualquier otro error de carga (archivo corrupto, sin clave `pipeline`) en `RuntimeError` cuyo mensaje indique ejecutar `uv run dvc repro`; no registrar payloads en ningún log (FR-012)

### User Story 1 — Estimar la probabilidad (P1)

- [X] T019 [US1] Implementar `POST /predict` en `src/saber11_ml_service/api/main.py` según `contracts/openapi.yaml` y `data-model.md` §7 (`PredictionResponse.prediction`, `PredictionResponse.label`, `PredictionResponse.probability`, `PredictionResponse.decision_threshold`, `PredictionResponse.score_reference`, `PredictionResponse.model_version`): llamar a `request.app.state.model.predict(profile.model_dump())`, usar la `prediction` que devuelve `ModelService.predict` (ya compara con el umbral **antes** de redondear) y redondear la probabilidad a 4 decimales solo para la respuesta; `decision_threshold` = `request.app.state.model.decision_threshold` (el de `Settings`), `score_reference` = `positive_score` del modelo, `model_version` = versión del artefacto, `disclaimer` = `DISCLAIMER`; capturar `ValueError`/`KeyError` → `HTTPException(422)` con mensaje genérico sin valores del perfil. La validación de entrada la hace `StudentProfile` sin cambios (`data-model.md` §2 `StudentProfile.fami_tienecomputador`, `StudentProfile.fami_tieneinternet` y demás campos)
- [X] T020 [US1] Implementar `GET /` en `src/saber11_ml_service/api/main.py`: devolver `FileResponse(STATIC_DIR / "index.html")` (FR-011)

### User Story 2 — Estado y metadatos (P2)

- [X] T021 [US2] Implementar `GET /health` en `src/saber11_ml_service/api/main.py` (FR-009, `research.md` R7): `HealthResponse(status="ok", model_loaded=True, model_version=<versión del artefacto>, uptime_seconds=round(time.monotonic() - request.app.state.started_at, 2))`
- [X] T022 [US2] Implementar `GET /model` en `src/saber11_ml_service/api/main.py` según el esquema `ModelInfo` de `contracts/openapi.yaml` (FR-010): `model_version`, `trained_at`, `target`, `score_reference`, `decision_threshold` aplicado (`Settings.threshold`), `features` (lista del artefacto = `FEATURE_COLUMNS`), `input_fields` (`RAW_FEATURES`), `metrics` (contenido de `app_settings.metrics_path` si existe, si no `null`) y `disclaimer`

### Verificación de la fase 3

- [X] T023 [US1] Ejecutar `uv run pytest` (suite completa) y dejarla en verde sin tocar `tests/`
- [X] T024 [US1] Levantar `uv run uvicorn saber11_ml_service.api.main:app --port 8000` y ejecutar los escenarios de `quickstart.md` §3: `curl -i localhost:8000/health` → 200 con `"model_loaded":true`; `curl -i -X POST localhost:8000/predict -H "Content-Type: application/json" -d @tests/payload.json` → 200; `-d '{"estu_genero":"F"}'` → 422; campo extra `punt_matematicas` → 422; `"fami_tieneinternet":"si"` → 422; `"cole_calendario":3` → 422; `"cole_calendario":"C"` y `""` → 200; JSON mal formado → 422; latencia con `curl -w "%{time_total}"` < 1 s. Pegar aquí la primera línea y el cuerpo de `/health` y `/predict` como evidencia
- [X] T025 [US2] Con Uvicorn local, `curl -s localhost:8000/model` → `features` sin `punt_*`, `score_reference: 300` y `metrics` con `roc_auc`; abrir `http://localhost:8000/` y `/docs` desde Windows
- [X] T026 Verificar el arranque sin modelo (`quickstart.md` §4): `MODEL_PATH=/tmp/no-existe.joblib uv run uvicorn saber11_ml_service.api.main:app --port 8001` termina con código distinto de 0, `Application startup failed` y un mensaje que indica `uv run dvc repro`
- [X] T027 Revisar `git status` y hacer commit `feat: implementa endpoints de la API` con `src/saber11_ml_service/api/main.py` (`api/model.py` no debe aparecer en `git status`)

**Checkpoint API ✅**: `uv run pytest` verde, `/health` 200, `/predict` 200 y `/docs` carga.

---

## Fase 4: Docker y evidencia del HTTP 200 — US3 (P3)

**Goal**: el servicio corre con un solo comando de Docker Compose en WSL, sin
root ni secretos (FR-013).

**Independent Test**: `docker compose up --build -d` y
`curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health` → `200`.

- [X] T028 [US3] Confirmar los prerrequisitos de la imagen sin modificar `Dockerfile`, `compose.yaml` ni `.dockerignore` (`research.md` R11): existen `models/model.joblib` y `reports/metrics.json` de la fase 2, y `.dockerignore` excluye `.env`, `data` y `tests`
- [X] T029 [US3] Ejecutar `docker compose up --build -d`, `docker compose ps` (esperado `Up (healthy)`) y `docker inspect --format='{{.State.Health.Status}}' saber11-api` (esperado `healthy`). Si el puerto 8000 está ocupado, liberar el puerto en lugar de editar `compose.yaml`
- [X] T030 [US3] Ejecutar `curl -i http://localhost:8000/health` (200, `"model_loaded":true`), `curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/health` (`200`) y `curl -i -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d @tests/payload.json` (200 con `disclaimer`); abrir `http://localhost:8000/` desde Windows (demo "Saber 11"). Pegar aquí la primera línea de cada `curl` como evidencia (principio VI)
- [X] T031 [US3] Verificar seguridad del contenedor: `docker compose exec api id -u` → `10001` (no root) y `docker compose exec api sh -c 'test ! -e /app/.env && echo sin-env'` → `sin-env`

**Checkpoint DOCKER ✅**: contenedor `healthy`, `curl` → `200` desde WSL y demo visible en Windows. (Sin cambios de código: no requiere commit propio; la evidencia se commitea en la fase 5.)

---

## Fase 5: Documentación y cierre

**Purpose**: README del equipo, evidencia registrada y verificación final de
reproducibilidad.

- [X] T032 [P] Actualizar `README.md` (guía §7): qué hace el servicio; requisitos (WSL, uv, Docker); comandos `uv sync`, `uv run dvc repro`, `uv run pytest`, `docker compose up --build`; cómo verificar el 200 con `curl`; umbral de decisión (0,5: `params.yaml → train.decision_threshold` para las métricas y `DECISION_THRESHOLD` para la API; si se cambia uno, cambiar el otro) y referencia 300; métricas obtenidas (ROC-AUC y línea base de `reports/metrics.json`); nota ética (disclaimer FR-008, sin puntajes por área, sin identificadores). Quitar las secciones del starter que ya no aplican (tabla de TODO, enlace a la solución)
- [X] T033 Con el contenedor en ejecución, generar `reports/evidencias.txt` con el bloque de la guía §7 (`docker compose ps`, `curl -i /health`, `curl -i -X POST /predict`) y copiar aquí, en la sección **Evidencia**, la primera línea de cada `curl` y el `roc_auc` (principio VI); después `docker compose down`
- [X] T034 Verificación final de reproducibilidad: `uv run dvc status` (sin cambios pendientes; un `uv run dvc repro` adicional no reejecuta etapas), `uv run pytest` en verde y `uv run ruff check .` sin errores en los archivos tocados
- [X] T035 Revisar `git status` (sin `data/`, `.env` ni cachés; `reports/evidencias.txt` queda fuera de git por `.gitignore`) y hacer commit `docs: actualiza README y registra evidencia del HTTP 200` con `README.md` y `specs/001-saber11-prediction-service/tasks.md`

**Checkpoint 200 ✅**: `uv run pytest` verde, `dvc status` limpio y evidencia de `curl` → 200 registrada abajo.

---

## Evidencia (principio VI)

Completar durante T008, T015, T024, T030 y T033.

```text
# Fase 1 — uv run pytest tests/test_features.py
5 passed in 0.26s

# Fase 1 — uv run dvc repro ingest prepare
OK ingest: 20,049 filas -> data/raw/saber11_20221.csv
OK prepare: train=16,039 test=4,010 positivos_train=45.1%
(train: 0=8800, 1=7239 · test: 0=2200, 1=1810)

# Fase 3 — uv run pytest
11 passed, 1 warning in 5.09s

# Fase 2 — uv run dvc repro train evaluate
OK evaluate: ROC-AUC=0.8676 accuracy=0.7815

# reports/metrics.json
roc_auc = 0.8676   baseline_accuracy = 0.5486   accuracy = 0.7815
decision_threshold = 0.5   threshold_score = 300.0
(precision=0.7448 recall=0.7851 f1=0.7644 brier=0.1464 · TN=1713 FP=487 FN=389 TP=1421)

# Fase 3 (Uvicorn local) — curl -i http://localhost:8000/health
HTTP/1.1 200 OK
{"status":"ok","model_loaded":true,"model_version":"1.0.0","uptime_seconds":13.57}

# Fase 3 (Uvicorn local) — curl -i -X POST http://localhost:8000/predict -d @tests/payload.json
HTTP/1.1 200 OK
{"prediction":0,"label":"no_alto","probability":0.076,"decision_threshold":0.5,"score_reference":300.0,"model_version":"1.0.0","disclaimer":"Estimación estadística con fines educativos y de análisis agregado. No debe usarse para decidir admisiones, becas ni para etiquetar a personas."}
latencia: 1.85s la primera petición (en frío); ~0.03s con el servidor caliente
422: solo estu_genero, extra punt_matematicas, fami_tieneinternet="si", cole_calendario=3, JSON mal formado
200: cole_calendario="C" y ""
GET /model: features sin punt_*, score_reference=300.0, metrics.roc_auc=0.8676 · GET / → 200 · /docs → 200
Sin modelo (MODEL_PATH=/tmp/no-existe.joblib): exit=3, "Application startup failed", mensaje indica `uv run dvc repro`

# Fase 4 (Docker) — docker compose up --build -d · docker compose ps
saber11-api   saber11-ml-service:1.0.0   "saber11-api"   api   Up 15 seconds (healthy)   0.0.0.0:8000->8000/tcp
docker inspect --format='{{.State.Health.Status}}' saber11-api → healthy (RestartCount=0)

# Fase 4 (Docker) — curl -i http://localhost:8000/health
HTTP/1.1 200 OK
{"status":"ok","model_loaded":true,"model_version":"1.0.0","uptime_seconds":7.73}
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health → 200

# Fase 4 (Docker) — curl -i -X POST http://localhost:8000/predict -d @tests/payload.json
HTTP/1.1 200 OK (con disclaimer) · GET / → 200 (demo "Saber 11")
docker compose exec api id -u → 10001 · /app/.env → sin-env

# Fase 5 (cierre) — reports/evidencias.txt (guía §7, contenedor en ejecución)
saber11-api   saber11-ml-service:1.0.0   "saber11-api"   api   Up 16 seconds (healthy)   0.0.0.0:8000->8000/tcp
curl -i http://localhost:8000/health → HTTP/1.1 200 OK
curl -i -X POST http://localhost:8000/predict -d @tests/payload.json → HTTP/1.1 200 OK
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health → 200
roc_auc = 0.8676 (baseline_accuracy = 0.5486)

# Fase 5 (cierre) — verificación final de reproducibilidad
uv run dvc status → Data and pipelines are up to date.
uv run dvc repro → las 4 etapas "didn't change, skipping"
uv run ruff check . → All checks passed!
uv run pytest → 11 passed, 1 warning in 2.83s
```

---

## Dependencies & Execution Order

### Phase Dependencies

- **Fase 1 (Datos)**: sin dependencias; bloquea todo lo demás.
- **Fase 2 (Modelo)**: depende de la fase 1 (`build_features`, parquet).
- **Fase 3 (API)**: depende de la fase 2 (`build_pipeline` para `tests/conftest.py`; `models/model.joblib` para `curl` local).
- **Fase 4 (Docker)**: depende de las fases 2 y 3 (la imagen copia el modelo y las métricas; el `HEALTHCHECK` llama a `/health`).
- **Fase 5 (Cierre)**: depende de todas las anteriores.

### User Story Dependencies

- **US1 (P1)**: tras las fases 1–2. Es el MVP.
- **US2 (P2)**: comparte `lifespan` y `ModelService` con US1 (T017–T018); los endpoints T021–T022 son independientes de `/predict`.
- **US3 (P3)**: necesita US1 y US2 funcionando (el `HEALTHCHECK` depende de `/health`).

### Within Each Phase

- Fase 1: T002 ∥ T003 → T004; T005 → T006 → T007; luego T008 → T009.
- Fase 2: T010 → T012; T011 y T013 en paralelo; T013 → T014; luego T015 → T016.
- Fase 3: T017 y T018 antes de T019–T022; T019–T022 tocan el mismo archivo (`api/main.py`), en secuencia; luego T023 → T024–T026 → T027.
- Fase 4: T028 → T029 → T030 → T031.
- Fase 5: T032 ∥ T033 → T034 → T035.

## Parallel Example

```text
# Fase 1: archivos distintos
T002/T003 en src/saber11_ml_service/features.py
T005      en src/saber11_ml_service/dataset.py

# Fase 2: archivos distintos
T011 en src/saber11_ml_service/modeling/train.py
T013 en src/saber11_ml_service/modeling/evaluate.py
```

## Implementation Strategy

### MVP (US1)

1. Fase 1 → Checkpoint DATA.
2. Fase 2 → Checkpoint MODEL (ROC-AUC ≥ 0,70 y > línea base).
3. Fase 3 hasta T019 + T023/T024 → `POST /predict` devuelve 200 localmente. **Detenerse y validar.**

### Entrega incremental

1. MVP (US1) → commit.
2. US2 (`/health`, `/model`) → `uv run pytest` verde → commit de la fase 3.
3. US3 (Docker) → `curl` → 200 en contenedor.
4. Cierre: README, evidencia, `dvc status` limpio → commit final.

Una fase a la vez (`CLAUDE.md`): no empezar la siguiente hasta pasar la
verificación de cierre de la actual.

---

## Phase 6: Convergence

- [X] T036 Corregir la sección "Verificar el HTTP 200" de `README.md`: quitar "valores fuera de catálogo" de la lista de entradas que responden `422` y documentar que solo `fami_tienecomputador`/`fami_tieneinternet` distintos de `Si`/`No` dan `422`, mientras que una categoría desconocida (o vacía) en los otros 10 campos responde `200` y el modelo la ignora per FR-003a (contradicts)
