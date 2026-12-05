# Saber 11 ML Service

Servicio que estima la **probabilidad de que un estudiante obtenga un puntaje
global ≥ 300** en la prueba Saber 11 (periodo 20221) a partir de variables
socioeconómicas y del colegio. Incluye:

- **Pipeline reproducible con DVC**: ingesta desde datos.gov.co → features →
  entrenamiento (`HistGradientBoostingClassifier` de scikit-learn) → métricas.
- **API FastAPI** con `POST /predict`, `GET /health`, `GET /model`, una demo
  web en `GET /` y documentación interactiva en `/docs`.
- **Imagen Docker** que corre sin root, sin secretos y con `HEALTHCHECK`.

## Requisitos

- Ubuntu en **WSL 2** (o Linux).
- [`uv`](https://docs.astral.sh/uv/) (gestiona Python 3.12 y las dependencias;
  no se usa `pip`).
- **Docker** con Docker Compose (Docker Desktop con integración WSL o Docker
  Engine dentro de WSL).
- Acceso a internet para descargar los datos (opcional: `SOCRATA_APP_TOKEN`
  en `.env` para evitar límites de tasa).

## Uso

```bash
uv sync                 # instala dependencias
cp .env.example .env    # opcional: ajusta la configuración
uv run dvc repro        # datos -> features -> modelo -> métricas
uv run pytest           # pruebas de contrato
docker compose up --build
```

Para desarrollo sin Docker:

```bash
uv run uvicorn saber11_ml_service.api.main:app --reload --port 8000
```

## Verificar el HTTP 200

Con el servicio en ejecución (Docker o Uvicorn):

```bash
curl -i http://localhost:8000/health
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/health   # -> 200
curl -i -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" -d @tests/payload.json
```

`/health` responde `200` con `"model_loaded":true`. `/predict` devuelve
`prediction`, `label`, `probability`, `decision_threshold`,
`score_reference`, `model_version` y `disclaimer`. Entradas inválidas (campos
faltantes o extra, tipos inválidos) responden `422`. Entre los valores, solo
`fami_tienecomputador` y `fami_tieneinternet` tienen catálogo cerrado: un valor
distinto de `Si`/`No` responde `422`. En los otros 10 campos, una categoría
desconocida (o vacía) **no** se rechaza: la respuesta es `200` y el modelo
ignora esa categoría (FR-003a). La demo está en
<http://localhost:8000/> y la documentación OpenAPI en
<http://localhost:8000/docs>.

Si el modelo no existe, la API no arranca y el mensaje indica ejecutar
`uv run dvc repro`.

## Umbral de decisión y referencia de puntaje

- **Referencia de puntaje: 300** (`params.yaml → prepare.threshold`). El
  target es `alto_desempeno = punt_global >= 300`.
- **Umbral de decisión: 0,5** sobre la probabilidad. Se configura en dos
  lugares que deben coincidir:
  - `params.yaml → train.decision_threshold`: el que usan las métricas.
  - Variable de entorno `DECISION_THRESHOLD` (`.env`): el que usa la API.

  Si cambias uno, cambia el otro (y ejecuta `uv run dvc repro`).

## Métricas obtenidas

Conjunto de prueba de 4.010 estudiantes (`reports/metrics.json`):

| Métrica | Valor |
|---|---:|
| ROC-AUC | **0,8676** |
| Accuracy | 0,7815 |
| Línea base (clase mayoritaria) | 0,5486 |
| Precisión | 0,7448 |
| Recall | 0,7851 |
| F1 | 0,7644 |
| Brier | 0,1464 |

El detalle y las limitaciones están en `reports/metrics.md`.

## Nota ética

- **Uso**: estimación estadística con fines educativos y de análisis
  agregado. **No debe usarse para decidir admisiones, becas ni para etiquetar
  a personas**; cada respuesta de `/predict` incluye este disclaimer.
- **Sin fuga de información**: el modelo **no** usa `punt_global` ni los
  puntajes por área (`punt_matematicas`, `punt_lectura_critica`, etc.) como
  entrada; la API rechaza esos campos con `422`.
- **Sin identificadores**: no se descargan ni se usan identificadores de
  estudiantes, y la API no registra los perfiles recibidos.
- **Sesgo**: las variables son socioeconómicas, así que el modelo refleja
  desigualdades estructurales; no describe la capacidad de una persona.

## Estructura

```text
src/saber11_ml_service/
  dataset.py          # ingesta (Socrata) y validación
  features.py         # features y target
  modeling/train.py   # pipeline de scikit-learn
  modeling/evaluate.py# métricas y reporte
  api/                # FastAPI y carga del modelo
dvc.yaml, params.yaml # pipeline y parámetros
specs/                # especificación (Spec Kit)
tests/                # pruebas de contrato
```
