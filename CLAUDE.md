# CLAUDE.md

## Entorno
- El proyecto corre en WSL (Ubuntu).
- Usa siempre `uv run` para Python, pytest y dvc (p. ej. `uv run pytest`, `uv run dvc repro`). No uses `pip`.

## Pruebas
- No modifiques nada en `tests/`: las pruebas son el contrato.
- Haz pasar las pruebas implementando el código, nunca cambiando las pruebas.

## Flujo de trabajo (Spec Kit)
- No implementes nada que no esté en `specs/.../tasks.md`.
- Trabaja una fase a la vez.

## Modelo
- No uses `punt_matematicas`, `punt_lectura_critica` ni otros puntajes por área como entrada del modelo.

## Git
- Al terminar cada fase o tarea de `tasks.md`, y después de que `uv run pytest` pase en lo que aplique, haz un commit con un mensaje claro en español (p. ej. `feat: implementa build_features`).
- Haz commits pequeños: uno por tarea o fase, no todo junto al final.
- Antes de hacer commit, revisa con `git status` que no estés incluyendo archivos que no deben versionarse (datos y modelos gestionados por DVC, secretos como `.env`, cachés).
- Excepción única: `models/model.joblib` sí se versiona en git (principio I de la constitución v1.1.0). Commitéalo solo después de regenerarlo con `uv run dvc repro`; nunca lo edites a mano ni lo copies de otra fuente.

## Referencias
- Guía del taller: `docs/guia_estudiante.md`.
