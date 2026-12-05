# Saber 11 ML Service Constitution

## Core Principles

### I. Reproducibilidad con uv y DVC

- Todo comando de Python, pruebas y pipeline MUST ejecutarse con `uv run`
  (p. ej. `uv run pytest`, `uv run dvc repro`). No se usa `pip` ni entornos
  instalados a mano.
- Las dependencias MUST declararse en `pyproject.toml` y fijarse en `uv.lock`,
  que se versiona en git.
- El flujo datos → features → modelo → métricas MUST estar declarado como
  etapas en `dvc.yaml`; todo hiperparámetro, semilla, umbral o tamaño de
  partición MUST vivir en `params.yaml`, no en el código.
- Datos crudos, datos procesados y artefactos de modelo MUST gestionarse con
  DVC y NUNCA versionarse directamente en git.
- Excepción única: `models/model.joblib` MAY versionarse en git para permitir
  el despliegue de un clic del taller (ver el comentario en `.gitignore`).
  Sigue siendo una salida de la etapa `train` de `dvc.yaml` (`cache: false`)
  con su hash en `dvc.lock`; MUST generarse solo con `uv run dvc repro`, nunca
  editarse a mano ni copiarse de otra fuente. Ningún otro dato ni artefacto
  de modelo queda cubierto por esta excepción.
- Cualquier persona MUST poder regenerar el modelo y sus métricas desde un
  clon limpio con `uv sync` y `uv run dvc repro`.

Razón: un resultado que no se puede regenerar no se puede auditar ni defender.

### II. Contrato HTTP estable

- El servicio expone `GET /health`, `GET /model`, `POST /predict` y una página
  de demostración en `GET /`. Nombres, métodos, campos y tipos de respuesta
  son un contrato público.
- La entrada de `/predict` MUST validarse con esquemas Pydantic estrictos:
  todos los campos requeridos y campos extra rechazados con HTTP 422.
- Toda respuesta de predicción MUST incluir `label`, `probability` (en [0, 1]),
  `model_version` y un `disclaimer`.
- Un cambio incompatible del contrato (quitar o renombrar campos, cambiar
  tipos o códigos de estado) MUST justificarse por escrito en la
  especificación y reflejarse primero en las pruebas de contrato.

Razón: los consumidores dependen de un contrato predecible; romperlo en
silencio rompe la confianza en el servicio.

### III. Pruebas automatizadas como contrato

- Las pruebas en `tests/` son el contrato del sistema y NO se modifican para
  hacerlas pasar; se hace pasar el código implementándolo correctamente.
- `uv run pytest` MUST pasar antes de cerrar cualquier tarea o fase y antes
  de cada commit que la registre.
- Cada endpoint, la construcción de features y la del target MUST tener
  cobertura de pruebas automatizadas, incluidos los casos de error (422).

Razón: las pruebas convierten la especificación en algo verificable por
máquina, no en una promesa.

### IV. Uso ético de datos educativos

- Los datos del Saber 11 provienen de fuentes abiertas (datos.gov.co) y MUST
  usarse solo con fines educativos y de análisis agregado.
- El servicio MUST NOT aceptar, almacenar ni registrar identificadores
  personales (nombres, documentos, códigos de estudiante); la validación
  estricta de entrada lo garantiza.
- Toda predicción MUST acompañarse de un disclaimer que indique su carácter
  educativo y que no debe usarse para decidir admisiones, becas ni para
  etiquetar personas.
- El umbral de decisión y la referencia de puntaje (300) MUST estar
  documentados y expuestos en `GET /model`.
- Las limitaciones del modelo (sesgos por variables socioeconómicas, error más
  costoso) MUST documentarse junto a las métricas.

Razón: los datos describen a personas reales en contextos de desigualdad;
una predicción sin límites explícitos puede causar daño.

### V. Sin fuga de información: puntajes por área prohibidos (NO NEGOCIABLE)

- Ningún puntaje por área (`punt_matematicas`, `punt_lectura_critica`,
  `punt_c_naturales`, `punt_sociales_ciudadanas`, `punt_ingles`, ni otro
  derivado de los resultados de la prueba) MUST usarse como entrada del
  modelo, ni directamente ni a través de variables derivadas.
- `punt_global` solo puede usarse para construir el target, nunca como
  feature.
- Las entradas del modelo se limitan a `FEATURE_COLUMNS` en `config.py`,
  que contiene solo contexto académico y socioeconómico; añadir columnas
  MUST revisarse contra esta regla.
- Un ROC-AUC sospechosamente alto MUST disparar una revisión de fuga antes de
  aceptar el modelo.

Razón: los puntajes por área componen el puntaje global; usarlos convierte
el modelo en una suma disfrazada y anula su valor.

### VI. Definición de terminado: HTTP 200 y una métrica

- Nada está terminado sin evidencia de un HTTP 200 del servicio en ejecución
  (local o en contenedor) y al menos una métrica de evaluación reportada.
- `uv run dvc repro` MUST producir `reports/metrics.json` con, como mínimo,
  ROC-AUC sobre el conjunto de prueba y la comparación con una línea base.
- La evidencia (respuesta 200 de `/health` o `/predict` y la métrica) MUST
  registrarse en la tarea o fase correspondiente.

Razón: "funciona en mi máquina" no es evidencia; un 200 y una métrica sí.

## Restricciones técnicas y de datos

- Entorno de ejecución: WSL (Ubuntu) con Python gestionado por `uv`.
- Stack: scikit-learn para el pipeline del modelo, FastAPI + Pydantic para la
  API, DVC para el pipeline de datos, Docker Compose para la ejecución
  empaquetada.
- Fuente de datos: API Socrata de datos.gov.co, corte y límite definidos en
  `params.yaml`.
- Secretos (`.env`, credenciales) y cachés MUST NOT versionarse en git.

## Flujo de trabajo y puertas de calidad

- Se sigue Spec Kit: constitución → `specify` → `plan` → `tasks` →
  `implement`. No se implementa nada que no esté en `specs/.../tasks.md`.
- Se trabaja una fase a la vez; cada fase cierra con `uv run pytest` en verde
  para lo que aplique.
- Cada tarea o fase cerrada se registra en un commit pequeño con mensaje
  claro en español, revisando antes `git status` para excluir datos,
  modelos (salvo la excepción de `models/model.joblib` del principio I),
  secretos y cachés.
- Puertas de calidad antes de dar por terminada una fase: pruebas verdes,
  pipeline DVC reproducible, sin columnas prohibidas en las features y, para
  las fases de API o despliegue, evidencia de HTTP 200.

## Governance

- Esta constitución prevalece sobre cualquier otra práctica del proyecto;
  `CLAUDE.md` y `docs/guia_estudiante.md` la complementan como guía operativa.
- Toda especificación, plan y lista de tareas MUST verificar el cumplimiento
  de estos principios (Constitution Check); cualquier excepción MUST
  justificarse por escrito en el plan.
- Enmiendas: se proponen por escrito, se documenta su impacto en
  especificaciones y pruebas, y se registran actualizando la versión y la
  fecha de última enmienda.
- Versionado semántico: MAJOR para eliminar o redefinir principios de forma
  incompatible; MINOR para añadir principios o secciones o ampliar guías de
  forma material; PATCH para aclaraciones y correcciones de redacción.

**Version**: 1.1.0 | **Ratified**: 2026-12-05 | **Last Amended**: 2026-12-05

### Historial de enmiendas

- **1.1.0** (2026-12-05) — MINOR. Principio I: se añade la excepción única
  que permite versionar `models/model.joblib` en git para el despliegue de un
  clic del taller; se ajusta en consecuencia la puerta de `git status` del
  flujo de trabajo. Impacto: `plan.md` y `research.md` (R10) de
  `specs/001-saber11-prediction-service/`; sin impacto en `tests/`.
- **1.0.0** (2026-12-05) — Ratificación inicial.
