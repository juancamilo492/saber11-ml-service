"""Aplicación FastAPI: health, metadatos y predicción.  ← TODO del equipo.

La API debe cumplir el contrato de `specs/.../contracts/openapi.yaml` (o el que
genere tu equipo con Spec Kit):

- `GET /health`  → 200 con status, model_loaded, model_version, uptime_seconds.
- `GET /model`   → 200 con versión, features, métricas y umbral.
- `POST /predict`→ 200 con predicción, probabilidad y disclaimer.
- `GET /`        → demo HTML (ya está en `api/static/index.html`).

La validación estricta la aporta `StudentProfile` (campos extra → 422).
El modelo se carga en el lifespan; si falta `models/model.joblib`, la app debe
fallar temprano con un mensaje que diga cómo generarlo.

Este archivo ya trae la estructura y las rutas; completa los cuerpos marcados
con TODO. No cambies el contrato sin actualizar la especificación.
"""

from __future__ import annotations

import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from saber11_ml_service.api.model import ModelService
from saber11_ml_service.api.schemas import (
    HealthResponse,
    PredictionResponse,
    StudentProfile,
)
from saber11_ml_service.config import RAW_FEATURES, Settings

STATIC_DIR = Path(__file__).parent / "static"
DISCLAIMER = (
    "Estimación estadística con fines educativos y de análisis agregado. "
    "No debe usarse para decidir admisiones, becas ni para etiquetar a personas."
)


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings()
    started_at = time.monotonic()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # FileNotFoundError ya indica `uv run dvc repro`; se deja propagar para
        # que el arranque falle temprano.
        try:
            app.state.model = ModelService(app_settings.model_path, app_settings.threshold)
        except FileNotFoundError:
            raise
        except Exception as exc:
            raise RuntimeError(
                f"No se pudo cargar el modelo en {app_settings.model_path}. "
                "Regenera el artefacto con `uv run dvc repro` antes de iniciar la API."
            ) from exc
        yield

    app = FastAPI(
        title="Saber 11 ML Service",
        description=(
            "Servicio de predicción construido en el taller **De Unnamed.ipynb a Status 200**. "
            "Estima la probabilidad de que un estudiante alcance 300+ puntos en Saber 11 "
            "a partir de su contexto académico y socioeconómico."
        ),
        version=app_settings.model_version,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.started_at = started_at
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/", include_in_schema=False)
    def demo() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/health", response_model=HealthResponse, tags=["operación"])
    def health(request: Request) -> HealthResponse:
        # La app solo arranca con el modelo cargado (fallo temprano en el lifespan).
        model: ModelService = request.app.state.model
        return HealthResponse(
            status="ok",
            model_loaded=True,
            model_version=model.version,
            uptime_seconds=round(time.monotonic() - request.app.state.started_at, 2),
        )

    @app.get("/model", tags=["operación"])
    def model_info(request: Request) -> dict:
        model: ModelService = request.app.state.model
        metrics_path: Path = request.app.state.settings.metrics_path
        metrics = (
            json.loads(metrics_path.read_text(encoding="utf-8"))
            if metrics_path.exists()
            else None
        )
        return {
            "model_version": model.version,
            "trained_at": model.trained_at,
            "target": model.target,
            "score_reference": model.positive_score,
            "decision_threshold": model.decision_threshold,
            "features": list(model.features),
            "input_fields": list(RAW_FEATURES),
            "metrics": metrics,
            "disclaimer": DISCLAIMER,
        }

    @app.post("/predict", response_model=PredictionResponse, tags=["predicción"])
    def predict(profile: StudentProfile, request: Request) -> PredictionResponse:
        model: ModelService = request.app.state.model
        try:
            # ModelService compara con el umbral antes de redondear.
            prediction, probability = model.predict(profile.model_dump())
        except (ValueError, KeyError):
            # Mensaje genérico: nunca se devuelven ni registran valores del perfil.
            raise HTTPException(
                status_code=422,
                detail="No se pudo calcular la predicción con los datos enviados.",
            ) from None
        return PredictionResponse(
            prediction=prediction,
            label="alto" if prediction == 1 else "no_alto",
            probability=round(probability, 4),
            decision_threshold=model.decision_threshold,
            score_reference=model.positive_score,
            model_version=model.version,
            disclaimer=DISCLAIMER,
        )

    return app


app = create_app()


def run() -> None:
    uvicorn.run(
        "saber11_ml_service.api.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        log_level=os.getenv("LOG_LEVEL", "info"),
    )


if __name__ == "__main__":
    run()
