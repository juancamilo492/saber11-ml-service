# Implementation Plan: Servicio de predicción de alto desempeño en Saber 11

**Branch**: `feature/estudiante` | **Date**: 2026-12-05 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-saber11-prediction-service/spec.md`

## Summary

Servicio HTTP que estima la probabilidad de que un perfil de 12 campos de
contexto (colegio y hogar, sin puntajes ni identificadores) alcance 300+
puntos en Saber 11. El enfoque **completa el starter existente** en lugar de
reescribirlo: se implementan los `TODO` de `dataset.py`, `features.py`,
`modeling/train.py`, `modeling/evaluate.py` y `api/main.py`, respetando
`dvc.yaml`, `params.yaml` (solo se añade `train.decision_threshold`),
`config.py`, `schemas.py` y las pruebas de contrato en `tests/`. El
pipeline DVC (`ingest → prepare → train → evaluate`) descarga el corte 20221
de datos.gov.co, deriva features ordinales/binarias, entrena un `Pipeline` de
scikit-learn (OneHotEncoder + SimpleImputer + HistGradientBoostingClassifier)
que se guarda completo en `models/model.joblib`, y publica métricas con línea
base. FastAPI expone `/`, `/health`, `/model` y `/predict`; Docker Compose lo
empaqueta en WSL. Decisiones detalladas en [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (`.python-version`, `requires-python = ">=3.12,<3.13"`), gestionado con `uv`

**Primary Dependencies**: scikit-learn (HistGradientBoostingClassifier), pandas, pyarrow, joblib, FastAPI + Pydantic v2, uvicorn, httpx, PyYAML; dev: DVC, pytest, ruff (todas ya en `pyproject.toml` / `uv.lock`)

**Storage**: archivos — CSV crudo y parquet (DVC, no git), `models/model.joblib` (salida DVC `cache: false`, versionada en git por la excepción del principio I), `reports/metrics.{json,md}`. Sin base de datos; las predicciones no se almacenan.

**Testing**: pytest (`uv run pytest`); pruebas de contrato existentes `tests/test_features.py`, `tests/test_api.py` con modelo sintético (`tests/conftest.py`)

**Target Platform**: Linux (WSL Ubuntu) local y contenedor Docker `python:3.12-slim` vía Docker Compose

**Project Type**: servicio web de ML (pipeline de datos + API HTTP) con estructura Cookiecutter Data Science

**Performance Goals**: p95 < 1 s por `POST /predict` con el servicio iniciado (inferencia de 1 fila ≈ ms)

**Constraints**: sin puntajes por área ni `punt_global` como entrada; validación estricta (422); no registrar payloads; contenedor sin root ni secretos; ROC-AUC ≥ 0,70 y superar la línea base

**Scale/Scope**: ~20 000 filas (límite 25 000 en `params.yaml`), 12 campos de entrada, 12 features, 4 endpoints, uso de taller (sin autenticación, baja concurrencia)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cómo lo cumple el plan | Estado |
|---|---|---|
| I. Reproducibilidad uv + DVC | Todo con `uv run`; dependencias ya fijadas en `uv.lock`; 4 etapas en `dvc.yaml` sin cambios; hiperparámetros, semilla, split, umbral de puntaje y **umbral de decisión** en `params.yaml` (R5); datos fuera de git; `models/model.joblib` en git como única excepción documentada en la constitución v1.1.0 (R10); `uv sync && uv run dvc repro` regenera todo | ✅ (con R5 y R10) |
| II. Contrato HTTP estable | `/`, `/health`, `/model`, `/predict` según `contracts/openapi.yaml`; `StudentProfile` con `extra="forbid"` y `Literal["Si","No"]`; respuesta con `label`, `probability`, `model_version`, `disclaimer` | ✅ |
| III. Pruebas como contrato | No se toca `tests/`; `uv run pytest` en verde al cerrar cada fase; las pruebas cubren features, target, endpoints y 422 | ✅ |
| IV. Uso ético | Sin identificadores (campos extra → 422); no se registran payloads; disclaimer FR-008 en cada predicción y en `/model`; umbral y referencia 300 en `/model`; limitaciones en `reports/metrics.md` | ✅ |
| V. Sin fuga (NO NEGOCIABLE) | `$select` de Socrata trae solo `RAW_FEATURES + punt_global`; `FEATURE_COLUMNS` sin `punt_*`; `punt_global` solo en `build_target`; revisión de fuga si AUC > 0,95 | ✅ |
| VI. HTTP 200 + métrica | `reports/metrics.json` con ROC-AUC y `baseline_accuracy`; evidencia de 200 en `/health` y `/predict` registrada en `tasks.md` (quickstart §6) | ✅ |
| Restricciones técnicas | scikit-learn, FastAPI + Pydantic, DVC, Docker Compose en WSL; `.env` fuera de git y de la imagen | ✅ |

**Resultado pre-research**: PASA (contra la constitución v1.1.0). El umbral
de decisión pasa a `params.yaml` (ver Complexity Tracking).

**Re-check post-diseño (Phase 1)**: PASA. `data-model.md` y los contratos no
introducen columnas nuevas en `FEATURE_COLUMNS`, mantienen el contrato HTTP
del starter (se añade `input_fields` en `/model`, aditivo) y, sin modelo, la
API no arranca, así que nunca devuelve probabilidades inventadas.

## Project Structure

### Documentation (this feature)

```text
specs/001-saber11-prediction-service/
├── spec.md
├── plan.md              # este archivo
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   ├── openapi.yaml     # contrato HTTP
│   └── artifacts.md     # contrato de funciones y artefactos del pipeline
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 (/speckit.tasks; no lo crea este comando)
```

### Source Code (repository root)

Estructura Cookiecutter Data Science existente. Se marca qué se toca.

```text
params.yaml                        # + train.decision_threshold (única adición)
dvc.yaml                           # sin cambios
.gitignore                         # sin cambios (mantiene !models/model.joblib)
Dockerfile, compose.yaml           # sin cambios
data/{raw,processed}/              # salidas DVC (no git)
models/model.joblib                # salida DVC, versionada en git (excepción, R10)
reports/metrics.json, metrics.md   # salidas DVC (evidencia)
src/saber11_ml_service/
├── config.py                      # sin cambios (FEATURE_COLUMNS, Settings)
├── dataset.py                     # implementar build_query, download_dataset, validate
├── features.py                    # implementar build_features, build_target
├── plots.py                       # sin cambios
├── modeling/
│   ├── train.py                   # implementar build_pipeline; umbral desde params
│   └── evaluate.py                # implementar compute_metrics; metrics.md con umbral y limitaciones
└── api/
    ├── schemas.py                 # sin cambios
    ├── model.py                   # sin cambios (archivo dado; recibe el umbral de Settings, R5)
    ├── main.py                    # implementar /, /health, /model, /predict, lifespan que falla temprano (umbral = Settings.threshold), DISCLAIMER
    └── static/index.html          # sin cambios
tests/                             # NO se modifica (contrato)
```

**Structure Decision**: proyecto único Python con layout `src/` de
Cookiecutter Data Science, ya presente en el repositorio. El trabajo se
organiza en fases que coinciden con las etapas del starter y de la guía:
**datos** (`dataset.py`, `features.py`) → **modelo** (`train.py`,
`evaluate.py`) → **API** (`api/main.py`) → **contenedor** (validación de
`Dockerfile`/`compose.yaml`) → **documentación/evidencia**.

## Complexity Tracking

No hay violaciones de la constitución v1.1.0 en el diseño. Se registran las
decisiones que se apartan del starter o que motivaron la enmienda:

| Decisión | Por qué es necesaria | Alternativa rechazada porque |
|---|---|---|
| Añadir `train.decision_threshold: 0.5` a `params.yaml` (aprobado) | Principio I exige que todo umbral viva en `params.yaml`; hoy 0,5 está fijo en `train.py`. Lo usan el artefacto y las métricas | Dejarlo en código viola el principio I; no se cambia ninguna clave existente |
| La API aplica `Settings.threshold` (`DECISION_THRESHOLD`, 0,5 por defecto), no el umbral del artefacto (aprobado) | `api/model.py` es un archivo dado del starter y no se modifica; ninguna prueba de `tests/` exige leer el umbral del artefacto | Leerlo del artefacto obligaría a cambiar `api/model.py`; el costo es mantener `params.yaml` y `DECISION_THRESHOLD` con el mismo valor (documentado en el README) |
| Versionar `models/model.joblib` en git (`.gitignore` del starter sin cambios) | El facilitador lo versiona a propósito para el despliegue de un clic; la constitución v1.1.0 lo documenta como única excepción del principio I | Sacarlo de git rompería el despliegue del taller |
| Sin modelo, la API no arranca (error que indica `uv run dvc repro`) | Decisión aprobada, alineada con el docstring de `api/main.py` y el caso borde del spec | Un modo degradado (`/health` 200 + `/predict` 503) ocultaría el fallo detrás de un contenedor "healthy" |
