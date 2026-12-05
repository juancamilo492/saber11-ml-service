# Quickstart: validación de extremo a extremo

Guía para comprobar que la funcionalidad cumple el spec. Contratos:
`contracts/openapi.yaml` y `contracts/artifacts.md`; campos:
`data-model.md`.

## Prerrequisitos

- WSL (Ubuntu) con `uv`, `git` y Docker (Docker Desktop con integración WSL o
  Docker Engine).
- Acceso a internet hacia `www.datos.gov.co` (o el CSV de respaldo del
  facilitador en `data/raw/saber11_20221.csv`).
- Opcional: `SOCRATA_APP_TOKEN` en `.env` (nunca se versiona).

```bash
cd saber11-ml-service
uv sync
```

## 1. Pruebas de contrato (SC-001)

```bash
uv run pytest
```

Esperado: todas las pruebas de `tests/test_features.py` y `tests/test_api.py`
pasan.

## 2. Pipeline reproducible (FR-014, SC-004)

```bash
uv run dvc repro
cat reports/metrics.json
```

Esperado:

```text
OK ingest: ~20,049 filas -> data/raw/saber11_20221.csv
OK prepare: train=~16,039 test=~4,010 positivos_train=~45%
OK train: ... -> models/model.joblib
OK evaluate: ROC-AUC=0.8x accuracy=0.7x
```

Comprobar en `reports/metrics.json`: `roc_auc >= 0.70`,
`accuracy > baseline_accuracy`, `decision_threshold == 0.5`,
`threshold_score == 300`. `reports/metrics.md` incluye la sección
**Limitaciones**. Un segundo `uv run dvc repro` no reejecuta etapas.

Revisión de fuga: `uv run python -c "from saber11_ml_service.config import FEATURE_COLUMNS; print(FEATURE_COLUMNS)"`
no lista ningún `punt_*`.

## 3. API local (US1, US2)

```bash
uv run uvicorn saber11_ml_service.api.main:app --port 8000
```

En otra terminal:

| Escenario | Comando | Esperado |
|---|---|---|
| Salud | `curl -s localhost:8000/health` | 200, `status: ok`, `model_loaded: true` |
| Metadatos | `curl -s localhost:8000/model` | 200, `features` = FEATURE_COLUMNS, `score_reference: 300`, `decision_threshold`, `metrics`, `disclaimer` |
| Predicción | `curl -s -X POST localhost:8000/predict -H "Content-Type: application/json" -d @tests/payload.json` | 200 con `probability`, `label`, `decision_threshold`, `score_reference`, `model_version`, `disclaimer` |
| Latencia (SC-002) | `curl -s -o /dev/null -w "%{time_total}\n" -X POST localhost:8000/predict -H "Content-Type: application/json" -d @tests/payload.json` | < 1 s |
| Campo faltante | `-d '{"estu_genero":"F"}'` | 422 |
| Campo extra | payload + `"punt_matematicas": 70` | 422 |
| Si/No inválido | payload con `"fami_tieneinternet": "si"` | 422 |
| Tipo inválido | payload con `"cole_calendario": 3` | 422 |
| Categoría desconocida | payload con `"cole_calendario": "C"` | 200 |
| Texto vacío | payload con `"cole_calendario": ""` | 200 |
| JSON mal formado | `-d '{'` | 422 |
| Demo | abrir `http://localhost:8000/` | página "Saber 11" con formulario |

Para variar un campo sin editar archivos:

```bash
jq '.cole_calendario = "C"' tests/payload.json | \
  curl -s -X POST localhost:8000/predict -H "Content-Type: application/json" -d @-
```

## 4. Modo degradado (caso borde)

```bash
MODEL_PATH=/tmp/no-existe.joblib uv run uvicorn saber11_ml_service.api.main:app --port 8001
curl -s localhost:8001/health          # 200, status: degraded, model_loaded: false
curl -s -o /dev/null -w "%{http_code}\n" -X POST localhost:8001/predict \
  -H "Content-Type: application/json" -d @tests/payload.json   # 503
```

## 5. Contenedor (US3, SC-006)

Requiere el paso 2 (la imagen copia `models/model.joblib` y
`reports/metrics.json`).

```bash
docker compose up --build -d
docker compose ps                                   # Up (healthy)
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/health   # 200
docker compose exec api id -u                       # 10001 (no root)
docker compose down
```

## 6. Evidencia (principio VI)

Registrar en la tarea/fase correspondiente de `tasks.md`: la salida de
`uv run pytest`, el `roc_auc` de `reports/metrics.json` y una respuesta 200 de
`/health` o `/predict` (local o en contenedor).
