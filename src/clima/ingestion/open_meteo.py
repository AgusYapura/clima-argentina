"""
Fuente dlt: histórico diario de Open-Meteo (ERA5) -> tabla raw_weather_daily.

Raw = los datos sin limpiar, tal cual llegan.
La limpieza (segundos a horas, texto ISO a timestamp) se hace en dbt (staging).
"""

import csv
from datetime import date, datetime, timezone
from pathlib import Path

import dlt
import requests

from clima.ingestion.variables import VARIABLES_DIARIAS, variables_como_texto

URL = "https://archive-api.open-meteo.com/v1/archive"

# Raíz del repo: este archivo está en src/clima/ingestion/
CAPITALES_CSV = Path(__file__).resolve().parents[3] / "dbt" / "seeds" / "capitales.csv"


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
        respuesta = requests.get(
            URL,
            params={
                "latitude": ubicacion["lat"],
                "longitude": ubicacion["lon"],
                "start_date": fecha_inicio,
                "end_date": fecha_fin,
                "timezone": ubicacion["zona_horaria"],
                "daily": variables_como_texto(),
            },
            timeout=60,
        )
        respuesta.raise_for_status()
        diario = respuesta.json()["daily"] 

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
