# Guía del estudiante

Taller **De Unnamed.ipynb a Status 200**. Al terminar vas a tener un servicio de
predicción corriendo en `http://localhost:8000` desde WSL, con un pipeline
reproducible y evidencia de `HTTP 200`.

> **Regla de oro:** ningún paso se considera hecho si no viste el resultado.
> Copia el comando, ejecútalo y compara con la salida esperada.

## Mapa de la ruta (90 min de creación)

| Min | Fase | Checkpoint |
|---:|---|---|
| 0–11 | Copiar el starter y arrancar | `uv sync`, `.dvc/`, `.specify/` |
| 11–23 | Especificar con Spec Kit | `spec.md`, `plan.md`, `tasks.md` |
| 23–38 | Datos + DVC | `dvc.lock`, parquet train/test |
| 38–53 | Modelo + métricas | `model.joblib`, ROC-AUC > 0,70 |
| 53–63 | Revisión de métricas y ética | una métrica y un límite explicados |
| 63–78 | API FastAPI | `pytest` verde, `/health` 200 |
| 78–93 | Docker + WSL | `compose` healthy, 200 en `:8000` |
| 93–101 | Cierre y evidencia | README, commit, demo |

Los tiempos son una guía. Si te bloqueas más de 8 minutos, pide ayuda: el
facilitador tiene la solución de referencia para desbloquearte, no para que la
copies.

---

## 0. ¿Cuál es el punto de partida? (2 min)

En este taller hay **dos carpetas** y no son lo mismo:

| Carpeta | Qué es | Cuándo la usas |
|---|---|---|
| [`starter/saber11-starter/`](starter/saber11-starter/) | Tu punto de partida: estructura, dependencias, DVC, Spec Kit y pruebas; el código de negocio tiene `TODO` | Siempre, al comenzar |
| [`saber11-ml-service/`](saber11-ml-service/) | La solución completa del facilitador | Solo si te bloqueas o para comparar al final |

**No empiezas clonando la solución.** Empiezas copiando el starter, escribes la
especificación y completas los `TODO` con ayuda de la IA. La solución de
referencia existe para que el taller no se caiga si alguien se atora.

### Qué trae el starter

```text
saber11-starter/
├── .specify/                 # Spec Kit ya inicializado
├── .opencode/commands/       # /speckit.constitution, /speckit.specify, ...
├── data/{raw,processed,...}/ # carpetas vacías
├── docs/                     # diccionario de datos y arquitectura
├── models/                   # aquí aparecerá model.joblib
├── src/saber11_ml_service/
│   ├── config.py             # features y rutas (dado)
│   ├── dataset.py            # TODO: ingesta
│   ├── features.py           # TODO: features + target
│   ├── modeling/train.py     # TODO: pipeline
│   ├── modeling/evaluate.py  # TODO: métricas
│   └── api/
│       ├── schemas.py        # contrato Pydantic (dado)
│       ├── model.py          # carga del modelo (dado)
│       └── main.py           # TODO: endpoints
├── tests/                    # contrato: falla hasta implementar
├── dvc.yaml                  # 4 etapas ya declaradas
├── params.yaml               # umbral, split, hiperparámetros
├── Dockerfile                # dado y funcional
├── compose.yaml              # dado y funcional
└── uv.lock                   # dependencias fijadas
```

Los `TODO` están marcados en el código con `raise NotImplementedError(...)` o
con comentarios `TODO:`. Las pruebas describen el contrato: al principio están
en rojo; cada fase las va poniendo en verde.

---

## 1. Arranque: copia el starter (9 min)

Abre **Ubuntu (WSL)**, no PowerShell. Verifica las herramientas:

```bash
uv --version
git --version
docker --version
docker compose version
opencode --version
```

Crea tu copia de trabajo:

```bash
cd /mnt/c/Users/casti/Documentos/workshop-estudia-2026
mkdir -p equipos
cp -r starter/saber11-starter equipos/equipo-01
cd equipos/equipo-01
git init
uv sync
uv run dvc init
git add .
git commit -m "chore: punto de partida del equipo"
```

> **Si tu usuario de Windows no es `casti`**, ajusta la ruta. El proyecto debe
> quedar dentro de `equipos/`, no dentro de `saber11-ml-service/`.

### La secuencia exacta (y lo que NO debes ejecutar)

```text
git init → uv sync → uv run dvc init → git add/commit → opencode
```

| Comando | ¿Lo ejecutas? | Por qué |
|---|---|---|
| `cookiecutter` / `ccds` | **No** | La estructura ya está en el starter. Solo en el apéndice “desde cero”. |
| `uv init` | **No** | El starter ya trae `pyproject.toml` y `uv.lock`. |
| `uv sync` | **Sí** | Crea `.venv` e instala las dependencias fijadas. |
| `uv add ...` | **No** | Las dependencias ya están declaradas. |
| `uv run dvc init` | **Sí** | Crea `.dvc/` en tu copia (el starter no lo trae a propósito). |
| `uv tool install specify-cli` | **No** | Spec Kit ya está inicializado en `.specify/`. Solo si falta. |
| `specify init` | **No** | `.specify/` y `.opencode/commands/` ya vienen en el starter. |
| `/speckit.*` en OpenCode | **Sí** | Es la parte de SDD que tu equipo debe ejecutar. |

Verifica que existen:

```bash
ls -a | grep -E "\.venv|\.dvc|\.specify|\.opencode"
```

Debes ver `.venv/`, `.dvc/`, `.specify/` y `.opencode/`. Si falta `.specify` o
`.opencode`, ejecuta una vez:

```bash
uv tool install specify-cli
specify init --here --force --script sh --integration opencode \
  --integration-options="--configure-ignore-file"
```

Comprueba que las pruebas están en rojo **a propósito**:

```bash
uv run pytest
```

Verás errores `NotImplementedError` y `501`. Eso no es un fracaso: es el
contrato que vas a cumplir. No las borres ni las cambies para “hacerlas pasar”.

Abre OpenCode en la carpeta:

```bash
opencode
```

---

## 2. Spec Kit: especifica antes de codificar (12 min)

### 2.1 El orden correcto

Spec-Driven Development (SDD) no es “pídele todo a la IA”. Es una conversación
estructurada en pasos. En el taller ejecutas estos, **en este orden**:

```text
constitution → specify → clarify → plan → tasks → analyze → implement → converge
```

| Comando | Qué hace | Artefacto |
|---|---|---|
| `/speckit.constitution` | Define o actualiza la constitución del proyecto (principios y restricciones). Se usa una vez. | `.specify/memory/constitution.md` |
| `/speckit.specify <descripción>` | Crea el directorio de la feature y `spec.md`. El texto después del comando es la descripción. | `specs/001-.../spec.md` |
| `/speckit.clarify` | Hace hasta 5 preguntas de aclaración sobre el spec y actualiza `spec.md`. | `spec.md` actualizado |
| `/speckit.plan` | Genera `plan.md`, `research.md`, `data-model.md`, `contracts/` y `quickstart.md`. | carpeta de la feature |
| `/speckit.tasks` | Genera `tasks.md` a partir del spec y el plan. | `tasks.md` |
| `/speckit.analyze` | Analiza la consistencia entre `spec.md`, `plan.md` y `tasks.md`. Es solo lectura. | informe de brechas |
| `/speckit.implement` | Ejecuta las tareas de `tasks.md`. En el taller, una fase a la vez. | código |
| `/speckit.converge` | Detecta brechas entre lo especificado y lo implementado, y agrega tareas pendientes al final de `tasks.md`. | `tasks.md` actualizado |
| `/speckit.checklist` | Genera checklists opcionales de calidad de requisitos. No son pruebas de implementación. | `checklists/*.md` |

### 2.2 Flujo típico y atajos

```text
/speckit.constitution
/speckit.specify Construye un servicio que...
/speckit.clarify
/speckit.plan
/speckit.tasks
/speckit.analyze
/speckit.implement
/speckit.converge
```

En el taller, si el tiempo aprieta, puedes omitir `clarify`, `analyze` y
`checklist`. No omitas `constitution`, `specify`, `plan`, `tasks` ni
`converge`. `/speckit.specify` puede crear una rama y una carpeta `specs/001-.../`;
el nombre exacto lo decide la herramienta, usa el que aparezca.

### 2.3 Ejecuta un comando a la vez

Dentro de OpenCode:

```text
/speckit.constitution Prioriza reproducibilidad con uv y DVC, un contrato HTTP
estable, pruebas automatizadas y uso ético de datos educativos. Nada está
terminado sin un HTTP 200 y una métrica. Prohíbe usar los puntajes por área como
entrada.
```

```text
/speckit.specify Construye un servicio que estime la probabilidad de que un
estudiante alcance 300+ puntos en Saber 11 usando su contexto académico y
socioeconómico. Expón GET /health, GET /model y POST /predict, valida la entrada
con campos estrictos, responde en menos de 1 segundo y ejecútalo con Docker
Compose en WSL. No uses punt_matematicas, punt_lectura_critica ni los demás
puntajes por área como entrada. Incluye un disclaimer ético y un umbral de
decisión documentado.
```

```text
/speckit.clarify
```

Responde solo lo que sepas; si una pregunta no aplica, dilo y sigue. El agente
actualiza `spec.md` con tus respuestas.

```text
/speckit.plan Usa Python 3.12 con uv, la estructura de Cookiecutter Data
Science, DVC para el pipeline, scikit-learn con HistGradientBoosting, FastAPI y
Docker Compose en WSL. Guarda el Pipeline completo en models/model.joblib y
prueba con pytest. El punto de partida ya tiene dvc.yaml, params.yaml y pruebas
de contrato: respétalos.
```

```text
/speckit.tasks
```

```text
/speckit.analyze
```

Es solo lectura: te dice si `spec.md`, `plan.md` y `tasks.md` se contradicen.
Corrige lo que encuentres **antes** de implementar.

### 2.4 Revisa antes de aceptar

Abre los archivos generados y pregúntate:

- ¿Cada criterio de aceptación se puede comprobar con un comando o una URL?
- ¿La IA inventó archivos, rutas o dependencias que no existen?
- ¿Falta el disclaimer, la exclusión de puntajes por área o el umbral?
- ¿El plan respeta el starter o propone reescribir todo desde cero?

Si algo está mal, corrígelo en `spec.md` o `plan.md`, no parchees el código a
ciegas.

**Checkpoint SPEC ✅** — existen `specs/001-.../spec.md`, `plan.md` y
`tasks.md`; al menos 3 criterios tienen un comando o una URL de verificación.

---

## 3. Datos + DVC (15 min)

### 3.1 Entiende lo que ya está declarado

```bash
cat dvc.yaml
cat params.yaml
```

`dvc.yaml` define cuatro etapas: `ingest`, `prepare`, `train` y `evaluate`.
DVC reconstruye solo lo que cambió. `params.yaml` fija el periodo `20221`, el
umbral 300, el split 80/20 y los hiperparámetros.

### 3.2 Implementa la ingesta y las features

Invoca **una fase a la vez** con `/speckit.implement` (o pega el prompt directo
en OpenCode; el comando es el mismo agente):

```text
/speckit.implement Implementa solo la fase de datos de tasks.md. Completa
dataset.py y features.py.
Requisitos:
- dataset.py: consulta SoQL a https://www.datos.gov.co/resource/kgxf-xxbe.json,
  filtra periodo 20221, selecciona las columnas de config.RAW_FEATURES y
  punt_global, valida columnas y guarda data/raw/saber11_20221.csv.
- features.py: implementa build_features y build_target. Deriva estrato,
  educación de madre/padre, personas del hogar, computador e internet. No uses
  puntajes por área.
- No toques train.py, evaluate.py, api/ ni Dockerfile.
Al terminar, ejecuta `uv run dvc repro ingest prepare` y muestra la salida.
```

Ejecuta tú mismo:

```bash
uv run dvc repro ingest prepare
```

Salida esperada:

```text
OK ingest: 20,049 filas -> data/raw/saber11_20221.csv
OK prepare: train=16,039 test=4,010 positivos_train=45.1%
```

Si la descarga falla, pide el CSV de respaldo al facilitador, cópialo a
`data/raw/saber11_20221.csv` y ejecuta:

```bash
uv run dvc repro prepare
```

**Checkpoint DATA ✅** — existen `dvc.lock`, `data/processed/train.parquet` y
`data/processed/test.parquet`; el target tiene ambas clases.

---

## 4. Modelo + métricas (15 min)

Prompt para OpenCode:

```text
/speckit.implement Implementa solo la fase de modelo de tasks.md. Completa
build_pipeline en modeling/train.py y compute_metrics en modeling/evaluate.py.
- Pipeline: OneHotEncoder para categóricas, SimpleImputer(median) para
  numéricas y HistGradientBoostingClassifier.
- Guarda el Pipeline completo; no reimplementes la limpieza en la API.
- Métricas: ROC-AUC, accuracy, precisión, recall, F1, Brier, línea base y
  matriz de confusión. Escribe reports/metrics.json y reports/metrics.md.
- No cambies dvc.yaml ni params.yaml.
Ejecuta `uv run dvc repro train evaluate` y muestra metrics.json.
```

Comandos:

```bash
uv run dvc repro train evaluate
cat reports/metrics.json
```

Salida esperada (los decimales pueden variar):

```text
OK train: 16,039 filas -> models/model.joblib (240 KB)
OK evaluate: ROC-AUC=0.8676 accuracy=0.7815
```

**Checkpoint MODEL ✅** — `models/model.joblib` existe, ROC-AUC > 0,70 y
accuracy > línea base (≈0,55).

### Revisión de 10 min: fuga y ética

Antes de seguir, responde con tu pareja:

1. ¿Por qué no usamos `punt_matematicas` como entrada? (fuga de información)
2. ¿Qué error duele más: decir “no alcanza” a quien sí alcanza, o al revés?
3. ¿Qué significa que el ROC-AUC sea 0,87 y la línea base 0,55?
4. ¿Qué NO debe hacer este modelo? (decidir admisiones, becas, etiquetar
   personas)

Si el modelo tiene un AUC sorprendentemente alto, sospecha: revisa que no haya
puntajes por área en `FEATURE_COLUMNS`.

---

## 5. API FastAPI (15 min)

Prompt:

```text
/speckit.implement Implementa solo la fase de API de tasks.md. Completa los
cuerpos TODO de api/main.py sin cambiar schemas.py:
- GET /health: 200 con status, model_loaded, model_version y uptime_seconds.
- GET /model: versión, features, métricas y umbral.
- POST /predict: usa ModelService, devuelve probabilidad redondeada, label,
  decision_threshold, score_reference, model_version y disclaimer.
- GET /: sirve api/static/index.html.
- Si el modelo lanza ValueError/KeyError, responde 422.
Ejecuta `uv run pytest tests/test_api.py` y muestra el resultado.
```

Comandos:

```bash
uv run pytest
uv run uvicorn saber11_ml_service.api.main:app --reload --port 8000
```

En otra terminal WSL:

```bash
curl -i http://localhost:8000/health
curl -i -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" -d @tests/payload.json
curl -i -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" -d '{"estu_genero":"F"}'
```

Esperado: `/health` 200, `/predict` 200 y el payload incompleto 422. Abre en
Windows `http://localhost:8000` y `http://localhost:8000/docs`.

**Checkpoint API ✅** — `pytest` verde, `/health` 200, `/predict` 200 y `/docs`
carga. Detén Uvicorn con `Ctrl+C`.

---

## 6. Docker + WSL: el HTTP 200 (15 min)

El `Dockerfile` y `compose.yaml` ya están resueltos en el starter. Léelos y
explica qué hace cada uno; no necesitas reescribirlos.

```bash
docker compose up --build -d
docker compose ps
curl -i http://localhost:8000/health
docker inspect --format='{{.State.Health.Status}}' saber11-api
```

Esperado: contenedor `Up (healthy)` y `HTTP/1.1 200 OK` con
`"model_loaded":true`. Desde Windows abre `http://localhost:8000`.

Si el puerto está ocupado:

```bash
docker compose down
# edita compose.yaml: "8001:8000"
docker compose up -d
curl -i http://localhost:8001/health
```

**Checkpoint DOCKER ✅** — contenedor `healthy`, 200 desde WSL y demo visible en
Windows.

---

## 7. Documenta, evidencia y cierra (8 min)

Actualiza el `README.md` de tu equipo con:

- qué hace el servicio;
- requisitos;
- `uv sync`, `uv run dvc repro`, `uv run pytest`, `docker compose up --build`;
- cómo verificar el 200;
- la nota ética.

Guarda la evidencia:

```bash
{
  echo "== docker compose ps =="
  docker compose ps
  echo "== health =="
  curl -i http://localhost:8000/health
  echo
  echo "== predict =="
  curl -i -X POST http://localhost:8000/predict \
    -H "Content-Type: application/json" -d @tests/payload.json
} | tee reports/evidencias.txt
```

Commit:

```bash
git add .
git commit -m "feat: servicio Saber 11 con pipeline, API y Docker"
```

**Checkpoint 200 ✅** — pega en el tablero la URL local y la primera línea del
`curl`.

### Demo de 3 minutos

| Tiempo | Qué dices o muestras |
|---:|---|
| 30 s | El problema: pasar de notebook a servicio |
| 60 s | `curl -i /health` y `/predict` en vivo |
| 30 s | Una métrica (ROC-AUC) y una limitación ética |
| 30 s | Una dificultad y cómo la resolviste |
| 30 s | Preguntas |

Todos los integrantes deben poder responder: ¿qué hace cada herramienta?, ¿qué
pasaría si falta el modelo?, ¿por qué no usas los puntajes por área?

---

## Apéndice A · Desde cero absoluto (opcional)

Esta ruta es para quien quiera ver **todo** el andamiaje. En el taller de 3
horas se usa el starter para no gastar 30 minutos en aprovisionamiento. El
orden importa:

### A.1 Crear la estructura con Cookiecutter Data Science

```bash
cd /mnt/c/Users/casti/Documentos/workshop-estudia-2026
mkdir -p equipos && cd equipos
uvx --from cookiecutter-data-science ccds
```

Responde:

- `project_name`: `saber11-equipo-01`
- `repo_name`: acepta el sugerido
- `module_name`: `saber11_equipo_01`
- `author_name`: tu nombre
- `description`: `Servicio de predicción Saber 11`
- `python_version`: `3.12`
- `open_source_license`: `MIT`
- El resto: valores por defecto

> **¿Y `uv init`?** No lo necesitas si usas Cookiecutter: la plantilla ya crea
> `pyproject.toml` y el paquete. `uv init --package` se usa cuando empiezas una
> carpeta vacía sin Cookiecutter; en ese caso tendrías que crear a mano `data/`,
> `models/`, `reports/`, `tests/`, etc.

### A.2 Git, uv, DVC y Spec Kit, en ese orden

```bash
cd saber11-equipo-01
git init
uv sync
uv add --dev dvc
uv run dvc init
uv tool install specify-cli
specify init --here --force --script sh --integration opencode \
  --integration-options="--configure-ignore-file"
git add .
git commit -m "chore: bootstrap"
```

Orden explicado:

1. `git init` antes de DVC y Spec Kit: ambos escriben configuración y necesitan
   un repositorio.
2. `uv sync` crea `.venv` e instala el proyecto y sus dependencias.
3. `uv add --dev dvc` añade DVC al grupo de desarrollo.
4. `uv run dvc init` crea `.dvc/`.
5. `specify init` crea `.specify/` y `.opencode/commands/`.
6. El commit guarda el punto de partida limpio.

### A.3 Llevar el starter a tu proyecto

Copia los archivos que el starter ya resolvió (`dvc.yaml`, `params.yaml`,
`config.py`, `schemas.py`, `tests/`, `Dockerfile`, `compose.yaml`) o créalos con
los prompts de las secciones 3–6. No copies `models/model.joblib` ni
`reports/metrics.json`: esos son salidas, no punto de partida.

### A.4 Ejecutar Spec Kit

Abre OpenCode y corre los comandos de la sección 2 en el mismo orden:
`constitution → specify → plan → tasks`. Después implementa por fases.

---

## Apéndice B · Si te bloqueas

1. Pide ayuda al facilitador; muéstrale el error y lo que ya intentaste.
2. El facilitador puede mostrarte el archivo equivalente de
   `saber11-ml-service/` para comparar.
3. Si copias un archivo de la referencia, **léelo y explica qué hace** antes de
   continuar. Copiar sin entender no cuenta para la rúbrica.
4. Nunca copies `models/model.joblib`, `reports/metrics.json` ni
   `data/processed/*` de la referencia: tu pipeline debe generarlos.

---

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError: saber11_ml_service` | No corriste `uv sync` o estás fuera de la carpeta | `cd` al proyecto y `uv sync` |
| `NotImplementedError: TODO` | Es el estado inicial del starter | Implementa la fase correspondiente |
| `dvc: command not found` | DVC no está instalado | `uv sync` y usa `uv run dvc ...` |
| `FileNotFoundError: model.joblib` | Falta el artefacto | `uv run dvc repro` |
| `Address already in use` | Otro proceso usa 8000 | `docker compose down` o `--port 8001` |
| `422 Unprocessable Entity` | JSON incompleto o con campo extra | Usa `tests/payload.json` |
| `503` en `/health` | El modelo no cargó | Revisa `docker compose logs api` |
| `permission denied` con Docker | Usuario sin permisos | `sudo usermod -aG docker $USER` y reinicia WSL |
| El navegador de Windows no abre `localhost:8000` | Reenvío de puertos | Prueba `127.0.0.1:8000` o `wsl --shutdown` |
| El contenedor “reinicia” solo | WSL se apagó por inactividad | Reabre Ubuntu y `docker compose up -d --wait` |
| `specify: command not found` | CLI no instalado | `uv tool install specify-cli` |
| `/speckit.*` no aparece en OpenCode | Falta `.opencode/commands/` | `specify init --here --force --script sh --integration opencode` |
| `Please tell me who you are` al hacer commit | Git sin identidad | `git config --global user.name "Tu Nombre"` y `git config --global user.email "tu@correo"` |

---

## Glosario mínimo

| Término | Definición rápida |
|---|---|
| **Pipeline** | Secuencia reproducible: datos → features → modelo → métricas |
| **DVC** | Ejecuta y versiona ese pipeline |
| **Artefacto** | Archivo generado, por ejemplo `model.joblib` |
| **API** | Contrato HTTP para que otro programa use el modelo |
| **Pydantic** | Valida que el JSON tenga los campos y tipos correctos |
| **Contenedor** | Código + dependencias + modelo que corre igual en otro lado |
| **WSL** | Linux dentro de Windows; allí corre Docker en este taller |
| **SDD** | Escribir la especificación antes que el código |
| **Starter** | Punto de partida con TODOs; no es la solución |
| **Fuga de información** | Usar como entrada algo que ya contiene la respuesta |

---

## Para seguir aprendiendo

- [Cookiecutter Data Science](https://cookiecutter-data-science.drivendata.org/)
- [uv](https://docs.astral.sh/uv/)
- [DVC](https://dvc.org/doc)
- [Spec Kit](https://github.com/github/spec-kit)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Docker Compose](https://docs.docker.com/compose/)
