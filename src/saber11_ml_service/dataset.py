"""Ingesta reproducible del conjunto de datos.  ← TODO del equipo.

Fuente: Resultados únicos Saber 11, ICFES, datos.gov.co.
Documentación: https://www.datos.gov.co/d/kgxf-xxbe

Contrato que debes cumplir:
- `build_query(params)` devuelve los parámetros SoQL para el API de Socrata.
- `download_dataset(params)` devuelve un DataFrame con RAW_FEATURES + punt_global.
- `validate(df)` falla con un mensaje claro si faltan columnas o hay muy pocas filas.
- `main()` guarda el CSV en `RAW_PATH` y reporta cuántas filas descargó.

La etapa de DVC `ingest` ejecuta `python -m saber11_ml_service.dataset`.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import httpx
import pandas as pd

from saber11_ml_service.config import RAW_FEATURES, RAW_PATH, TARGET_COLUMN, load_params

RETRIES = 3
TIMEOUT_SECONDS = 90
MIN_ROWS = 1_000
REQUIRED_COLUMNS = [*RAW_FEATURES, TARGET_COLUMN]


def build_query(params: dict) -> dict[str, str]:
    """Construye la consulta SoQL.

    Pistas:
    - Selecciona solo las columnas de RAW_FEATURES y TARGET_COLUMN.
    - Filtra por `periodo` con el valor de params.yaml.
    - Ordena por `:id` y usa `$limit` para no traer todo el dataset.
    """
    return {
        "$select": ",".join(REQUIRED_COLUMNS),
        "$where": f"periodo='{params['periodo']}'",
        "$order": ":id",
        "$limit": str(params["limit"]),
    }


def download_dataset(params: dict) -> pd.DataFrame:
    """Descarga el corte y devuelve un DataFrame.

    Pistas:
    - Usa `httpx.get(params["source"], params=build_query(params), timeout=...)`.
    - Reintenta hasta RETRIES veces con una espera creciente.
    - Si la respuesta no trae filas, lanza un error explicativo.
    - Puedes enviar `SOCRATA_APP_TOKEN` en la cabecera `X-App-Token` si existe.
    """
    headers = {}
    token = os.getenv("SOCRATA_APP_TOKEN")
    if token:
        headers["X-App-Token"] = token

    last_error: Exception | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            response = httpx.get(
                params["source"],
                params=build_query(params),
                headers=headers,
                timeout=TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            rows = response.json()
            break
        except (httpx.HTTPError, ValueError) as error:
            last_error = error
            print(f"Intento {attempt}/{RETRIES} fallido: {type(error).__name__}")
            if attempt < RETRIES:
                time.sleep(2 * attempt)
    else:
        raise RuntimeError(
            f"No se pudo descargar {params['source']} tras {RETRIES} intentos. "
            "Revisa la conexión o usa el CSV de respaldo en data/raw/."
        ) from last_error

    if not rows:
        raise RuntimeError(
            f"La consulta no devolvió filas (periodo={params['periodo']!r}). "
            "Revisa `ingest.periodo` en params.yaml."
        )
    return pd.DataFrame(rows)


def validate(df: pd.DataFrame) -> None:
    """Valida que el DataFrame tenga las columnas y el tamaño mínimos."""
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas en los datos descargados: {missing}")
    if len(df) < MIN_ROWS:
        raise ValueError(
            f"Muy pocas filas: {len(df):,} (mínimo {MIN_ROWS:,}). Revisa la consulta de ingesta."
        )


def main() -> None:
    params = load_params()["ingest"]
    df = download_dataset(params)
    validate(df)
    output = Path(RAW_PATH)
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output, index=False, encoding="utf-8")
    print(f"OK ingest: {len(df):,} filas -> {output}")


if __name__ == "__main__":
    main()
