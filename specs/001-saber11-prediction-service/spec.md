# Feature Specification: Servicio de predicción de alto desempeño en Saber 11

**Feature Branch**: `feature/estudiante`

**Created**: 2026-12-05

**Status**: Draft

**Input**: User description: "Construye un servicio que estime la probabilidad de que un estudiante alcance 300+ puntos en Saber 11 usando su contexto académico y socioeconómico. Expón GET /health, GET /model y POST /predict, valida la entrada con campos estrictos, responde en menos de 1 segundo y ejecútalo con Docker Compose en WSL. No uses punt_matematicas, punt_lectura_critica ni los demás puntajes por área como entrada. Incluye un disclaimer ético y un umbral de decisión documentado."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Estimar la probabilidad de alto desempeño para un perfil (Priority: P1)

Una persona analista (docente, investigadora o estudiante del taller) envía el
perfil académico y socioeconómico de un estudiante —12 campos de contexto del
colegio y del hogar, sin datos personales ni puntajes de la prueba— y recibe la
probabilidad estimada de que ese perfil alcance 300 o más puntos en el puntaje
global de Saber 11, una etiqueta (`alto` / `no_alto`) según un umbral de
decisión documentado, la versión del modelo que respondió y un aviso ético.

**Why this priority**: es el valor central del servicio; sin predicción no hay
producto. Todo lo demás (salud, metadatos, contenedor) existe para sostenerla.

**Independent Test**: enviar el perfil de ejemplo (`tests/payload.json`) a
`POST /predict` y comprobar HTTP 200 con `probability` en [0, 1], `label` en
{`alto`, `no_alto`}, `model_version` y `disclaimer`
(`uv run pytest tests/test_api.py::test_predict`).

**Acceptance Scenarios**:

1. **Given** un modelo entrenado y cargado, **When** se envía un perfil válido
   con los 12 campos, **Then** el servicio responde HTTP 200 con
   `probability` en [0, 1], `label`, `decision_threshold`, `score_reference`
   (300), `model_version` y un `disclaimer` que menciona su carácter educativo.
2. **Given** un perfil válido, **When** la probabilidad es mayor o igual al
   umbral de decisión, **Then** la etiqueta es `alto`; si es menor, `no_alto`.
3. **Given** un perfil al que le falta un campo (p. ej. `fami_tieneinternet`),
   **When** se envía, **Then** el servicio responde HTTP 422 y no produce
   predicción.
4. **Given** un perfil con un campo no previsto (p. ej. `nombre_estudiante` o
   `punt_matematicas`), **When** se envía, **Then** el servicio responde HTTP
   422 y no almacena ni registra ese valor.
5. **Given** un perfil con un tipo inválido (p. ej. un número donde se espera
   texto), **When** se envía, **Then** el servicio responde HTTP 422.
6. **Given** un perfil con `fami_tienecomputador` o `fami_tieneinternet`
   distinto de `Si` o `No` (p. ej. `"Tal vez"` o `"si"`), **When** se envía,
   **Then** el servicio responde HTTP 422.
7. **Given** un perfil con un valor no previsto en otro campo de texto (p. ej.
   `cole_calendario: "C"`), **When** se envía, **Then** el servicio responde
   HTTP 200 y el modelo ignora esa categoría desconocida.

---

### User Story 2 - Consultar el estado y los metadatos del modelo (Priority: P2)

Quien opera o consume el servicio necesita saber si está vivo y listo para
predecir, y qué modelo está respondiendo: versión, variables de entrada usadas,
métricas de evaluación, umbral de decisión y referencia de puntaje (300). Así
puede auditar que no se usen puntajes por área y entender cómo interpretar la
etiqueta.

**Why this priority**: sin estado y metadatos no se puede monitorear el
servicio ni auditar el umbral y las variables, que la constitución exige
exponer; pero solo aporta valor si ya existe la predicción.

**Independent Test**: `curl http://localhost:8000/health` devuelve 200 con
`status: "ok"` y `model_loaded: true`; `curl http://localhost:8000/model`
devuelve la lista de variables y `score_reference: 300`
(`uv run pytest tests/test_api.py::test_health tests/test_api.py::test_model_metadata`).

**Acceptance Scenarios**:

1. **Given** el servicio en ejecución con el modelo cargado, **When** se
   consulta `GET /health`, **Then** responde HTTP 200 con `status` = `ok`,
   `model_loaded` = `true`, `model_version` y el tiempo en ejecución.
2. **Given** el servicio en ejecución, **When** se consulta `GET /model`,
   **Then** responde HTTP 200 con la versión, la lista exacta de variables de
   entrada, las métricas de evaluación disponibles, el umbral de decisión, la
   referencia de puntaje (300) y el disclaimer.
3. **Given** la lista de variables expuesta en `GET /model`, **When** se
   revisa, **Then** no contiene `punt_global` ni ningún puntaje por área.

---

### User Story 3 - Ejecutar el servicio empaquetado en un solo comando (Priority: P3)

Una persona del taller, desde un clon limpio en WSL con el modelo ya generado,
levanta el servicio completo con Docker Compose y lo usa desde el navegador
(página de demostración en `GET /`) o con `curl`, sin instalar dependencias a
mano.

**Why this priority**: hace el servicio reproducible y entregable, pero el
valor ya existe ejecutándolo localmente.

**Independent Test**: `docker compose up --build` y luego
`curl -s http://localhost:8000/health` devuelve HTTP 200; abrir
`http://localhost:8000/` muestra una página que menciona "Saber 11".

**Acceptance Scenarios**:

1. **Given** un clon con el modelo generado, **When** se ejecuta
   `docker compose up --build`, **Then** el servicio queda disponible en el
   puerto 8000 y `GET /health` responde HTTP 200.
2. **Given** el contenedor en ejecución, **When** se abre `GET /`, **Then**
   se muestra una página de demostración que permite enviar un perfil y ver la
   probabilidad, la etiqueta y el disclaimer.
3. **Given** el contenedor en ejecución, **When** se inspecciona el proceso,
   **Then** no corre como superusuario y no contiene secretos.

---

### Edge Cases

- **Valor vacío** en un campo de texto (p. ej. `cole_calendario: ""`): se
  trata como "Sin dato" y el servicio responde HTTP 200.
- **Valor desconocido** (no visto en entrenamiento) en cualquiera de los 10
  campos de texto libre: no se rechaza; el servicio responde HTTP 200 y el
  modelo ignora esa categoría (no aporta señal a la predicción).
- **Valor fuera de `Si`/`No`** en `fami_tienecomputador` o
  `fami_tieneinternet` (incluidas variantes como `"si"`, `"Sí"` o `""`):
  HTTP 422.
- **Respuestas "No sabe" en educación de los padres**: se tratan como dato
  faltante (sin nivel ordinal) y la predicción sigue siendo posible.
- **"Sin Estrato"**: se interpreta como estrato 0, no como error.
- **Modelo no disponible al arrancar** (archivo ausente o corrupto): el
  servicio no arranca; falla al iniciar con un error claro que indica
  ejecutar `uv run dvc repro`. Nunca queda sirviendo sin modelo ni devuelve
  una probabilidad inventada.
- **Error interno al predecir con datos inválidos para el modelo**: responde
  HTTP 422 con un mensaje que no expone datos del perfil.
- **Cuerpo vacío o JSON mal formado**: HTTP 422.
- **Probabilidad exactamente igual al umbral**: se etiqueta como `alto`
  (comparación "mayor o igual").
- **Intento de enviar puntajes por área o `punt_global`**: se rechaza como
  campo extra (HTTP 422).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El servicio MUST estimar la probabilidad (valor en [0, 1]) de
  que un perfil alcance 300 o más puntos en el puntaje global de Saber 11.
- **FR-002**: La entrada de predicción MUST consistir exactamente en 12 campos
  de contexto: `cole_area_ubicacion`, `cole_calendario`, `cole_caracter`,
  `cole_jornada`, `cole_naturaleza`, `estu_genero`, `fami_educacionmadre`,
  `fami_educacionpadre`, `fami_estratovivienda`, `fami_personashogar`,
  `fami_tienecomputador`, `fami_tieneinternet`.
- **FR-003**: El servicio MUST rechazar con HTTP 422 cualquier solicitud de
  predicción a la que le falte un campo requerido, que incluya campos no
  previstos o que tenga tipos inválidos. `fami_tienecomputador` y
  `fami_tieneinternet` solo aceptan `Si` o `No`; cualquier otro valor MUST
  rechazarse con HTTP 422.
- **FR-003a**: En los otros 10 campos, un valor de texto no previsto MUST NOT
  rechazarse: el servicio MUST responder HTTP 200 y el modelo MUST ignorar la
  categoría desconocida en lugar de fallar.
- **FR-004**: El modelo MUST NOT usar como entrada `punt_global`,
  `punt_matematicas`, `punt_lectura_critica`, `punt_c_naturales`,
  `punt_sociales_ciudadanas`, `punt_ingles` ni ninguna variable derivada de
  resultados de la prueba; `punt_global` solo define la variable objetivo.
- **FR-005**: Cada respuesta de predicción MUST incluir `probability`,
  `label` (`alto` / `no_alto`), `decision_threshold`, `score_reference`,
  `model_version` y `disclaimer`.
- **FR-006**: La etiqueta MUST ser `alto` cuando la probabilidad sea mayor o
  igual al umbral de decisión y `no_alto` en caso contrario.
- **FR-007**: El umbral de decisión (0,5 sobre la probabilidad) y la
  referencia de puntaje (300) MUST estar declarados en la configuración del
  proyecto, documentados junto a las métricas y expuestos en `GET /model`.
- **FR-008**: El disclaimer MUST indicar que la estimación tiene fines
  educativos y de análisis agregado, y que no debe usarse para decidir
  admisiones, becas ni para etiquetar personas.
- **FR-009**: `GET /health` MUST responder con el estado del servicio, si el
  modelo está cargado, la versión del modelo y el tiempo en ejecución.
- **FR-010**: `GET /model` MUST responder con la versión del modelo, la lista
  de variables de entrada, las métricas de evaluación disponibles, el umbral
  de decisión, la referencia de puntaje y el disclaimer.
- **FR-011**: `GET /` MUST servir una página de demostración que identifique
  el servicio como relacionado con Saber 11 y permita enviar un perfil.
- **FR-012**: El servicio MUST NOT almacenar ni registrar identificadores
  personales ni los payloads completos de las solicitudes.
- **FR-013**: El servicio MUST poder ejecutarse con un único comando de
  Docker Compose en WSL, con el modelo empaquetado y sin secretos en la
  imagen.
- **FR-014**: El modelo y sus métricas MUST poder regenerarse desde un clon
  limpio con el pipeline reproducible del proyecto, produciendo como mínimo
  ROC-AUC en el conjunto de prueba y la comparación con una línea base.
- **FR-015**: Las limitaciones del modelo (sesgos por variables
  socioeconómicas, cuál error es más costoso) MUST documentarse junto a las
  métricas.

### Key Entities *(include if feature involves data)*

- **Perfil del estudiante**: los 12 campos de contexto del colegio (área,
  calendario, carácter, jornada, naturaleza), del estudiante (género) y del
  hogar (educación de madre y padre, estrato, personas en el hogar, acceso a
  computador e internet). No contiene identificadores ni puntajes.
- **Predicción**: probabilidad, etiqueta, umbral aplicado, referencia de
  puntaje, versión del modelo y disclaimer. Es efímera: no se almacena.
- **Modelo**: artefacto versionado con su versión, fecha de entrenamiento,
  lista de variables, umbral de decisión, referencia de puntaje, variable
  objetivo (`alto_desempeno` = `punt_global` ≥ 300) y número de filas de
  entrenamiento.
- **Métricas de evaluación**: ROC-AUC, accuracy, precisión, recall, F1, Brier
  y línea base sobre el conjunto de prueba.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de las pruebas de contrato pasan
  (`uv run pytest` en verde).
- **SC-002**: El 95 % de las solicitudes de predicción con un perfil válido
  reciben respuesta en menos de 1 segundo con el servicio ya iniciado
  (verificable con `curl -w "%{time_total}" -X POST
  http://localhost:8000/predict -d @tests/payload.json -H "Content-Type:
  application/json"`).
- **SC-003**: El 100 % de las solicitudes con campos faltantes, extra, de tipo
  inválido o con un valor distinto de `Si`/`No` en `fami_tienecomputador` o
  `fami_tieneinternet` son rechazadas con HTTP 422; el 100 % de las
  solicitudes cuyo único problema es una categoría desconocida en otro campo
  reciben HTTP 200.
- **SC-004**: El modelo supera a la línea base y alcanza ROC-AUC ≥ 0,70 en el
  conjunto de prueba, reportado en `reports/metrics.json` tras
  `uv run dvc repro`.
- **SC-005**: 0 puntajes por área ni `punt_global` en la lista de variables
  expuesta por `GET /model`.
- **SC-006**: Tras `docker compose up --build`,
  `curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health`
  devuelve `200`.
- **SC-007**: El 100 % de las respuestas de predicción incluyen el disclaimer
  y el umbral de decisión aplicado.

## Assumptions

- Los usuarios son docentes, investigadores y estudiantes del taller que usan
  el servicio con fines educativos; no es un servicio de producción para
  decisiones sobre personas.
- El servicio es de acceso abierto, sin autenticación, porque no maneja datos
  personales y su uso es de demostración.
- Los datos provienen del corte `periodo = "20221"` de Saber 11 publicado en
  datos.gov.co, según `params.yaml`.
- El umbral de 300 puntos es una decisión de diseño del taller (divide el corte
  en ~45 % / ~55 %), no una categoría oficial del ICFES.
- El umbral de decisión sobre la probabilidad es 0,5 por defecto; cualquier
  cambio se hace en la configuración y se refleja en `GET /model`.
- Los valores categóricos siguen el diccionario de datos
  (`docs/data_dictionary.md`). La validación de entrada solo restringe
  `fami_tienecomputador` y `fami_tieneinternet` a `Si`/`No` (otro valor → 422);
  los demás campos aceptan cualquier texto, los vacíos se tratan como
  "Sin dato" y las categorías desconocidas las ignora el modelo.
- El objetivo de 1 segundo se mide con el servicio ya iniciado (sin contar el
  arranque en frío) y para una solicitud individual.
- Ya existen en el repositorio el pipeline DVC, `params.yaml`, el esquema de
  entrada con el perfil de ejemplo y las pruebas de contrato; esta
  funcionalidad los respeta y no los reescribe.
- La página de demostración, el despliegue en la nube y CORS abierto son
  apoyos para el taller; restringir CORS a dominios conocidos queda fuera de
  alcance.
