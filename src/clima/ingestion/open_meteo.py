"""
Fuente dlt: histórico diario de Open-Meteo (ERA5) -> tabla raw_weather_daily.

Raw = los datos sin limpiar, tal cual llegan.
La limpieza (segundos a horas, texto ISO a timestamp) se hace en dbt (staging).
"""

import csv
import logging
import time
from datetime import date, datetime, timezone
from pathlib import Path

import dlt
import requests

from clima.ingestion.variables import VARIABLES_DIARIAS, variables_como_texto

URL = "https://archive-api.open-meteo.com/v1/archive"

# Raíz del repo: este archivo está en src/clima/ingestion/
CAPITALES_CSV = Path(__file__).resolve().parents[3] / "dbt" / "seeds" / "capitales.csv"

# --- Reintentos ---
MAX_INTENTOS = 5         
ESPERA_INICIAL = 1        # segundos; se duplica en cada reintento

CODIGOS_REINTENTABLES = {429, 500, 502, 503, 504}

logger = logging.getLogger(__name__)


class ErrorOpenMeteo(RuntimeError):
    """el error dice por qué falló y quién tiene el problema: Open-Meteo, la red, o el código."""


def pedir_json(params, max_intentos=MAX_INTENTOS, espera_inicial=ESPERA_INICIAL):
    """Hace el GET a Open-Meteo y devuelve el JSON. Reintenta con espera creciente."""
    espera = espera_inicial
    ultimo_error = ""

    for intento in range(1, max_intentos + 1):
        try:
            respuesta = requests.get(URL, params=params, timeout=60)
        except (requests.ConnectionError, requests.Timeout) as e:
            # Error de red
            ultimo_error = f"error de red ({type(e).__name__})"
        else:
            if respuesta.status_code == 200:
                return respuesta.json()

            ultimo_error = f"HTTP {respuesta.status_code}"
            if respuesta.status_code not in CODIGOS_REINTENTABLES:
                raise ErrorOpenMeteo(f"Open-Meteo rechazó el pedido ({ultimo_error}): {respuesta.text[:300]}")

        if intento < max_intentos:
            logger.warning(
                "Open-Meteo falló (%s). Intento %s de %s; espero %s s y reintento.",
                ultimo_error, intento, max_intentos, espera,
            )
            time.sleep(espera)
            espera *= 2  # backoff exponencial

    raise ErrorOpenMeteo(
        f"Open-Meteo no respondió bien después de {max_intentos} intentos. Último error: {ultimo_error}"
    )


def leer_ubicaciones(location_ids=None):
    """Lee capitales.csv y devuelve solo las filas con activa = true (y las ids pedidas, si se pasan)."""
    with open(CAPITALES_CSV, encoding="utf-8-sig", newline="") as f:
        filas = [fila for fila in csv.DictReader(f) if fila["activa"].strip().lower() == "true"]
    if location_ids is not None:
        filas = [fila for fila in filas if int(fila["location_id"]) in location_ids]
    return filas


# primary_key + merge: si el mismo (location_id, fecha) llega de nuevo, se actualiza la fila en vez de duplicarla.
@dlt.resource(
    name="raw_weather_daily",
    write_disposition="merge",
    primary_key=["location_id", "fecha"],
)
def historico_diario(fecha_inicio, fecha_fin, location_ids=None):
    """Pide a la API el histórico de cada ubicación activa y entrega una fila por día."""
    for ubicacion in leer_ubicaciones(location_ids):
        respuesta = pedir_json(
            {
                "latitude": ubicacion["lat"],
                "longitude": ubicacion["lon"],
                "start_date": fecha_inicio,
                "end_date": fecha_fin,
                "timezone": ubicacion["zona_horaria"],
                "daily": variables_como_texto(),
            }
        )
        diario = respuesta["daily"]

        fecha_carga = datetime.now(timezone.utc)
        filas = []
        for i, dia in enumerate(diario["time"]):
            fila = {"location_id": int(ubicacion["location_id"]), "fecha": date.fromisoformat(dia)}
            for variable in VARIABLES_DIARIAS:
                fila[variable] = diario[variable][i]
            fila["fuente"] = "era5"
            fila["fecha_carga"] = fecha_carga
            filas.append(fila)
        yield filas