"""
Lanza la ingesta del histórico diario hacia MotherDuck (raw.raw_weather_daily).

Correr desde la raíz del repo:
    uv run python src/clima/ingestion/run_ingesta.py
"""

import os

import dlt
from dotenv import load_dotenv

from clima.ingestion.open_meteo import historico_diario

load_dotenv(override=True)  # el .env pisa variables de sistema viejas

# --- MODO PRUEBA: cambiar a None / fechas completas para la carga real ---
UBICACIONES_PRUEBA = [2]  # La Plata. None = todas las ubicaciones activas
FECHA_INICIO = "2024-01-01"
FECHA_FIN = "2024-12-31"


def main():
    base = os.environ["CLIMA_DB"]

    # No permite que la prueba (1 ciudad, 1 año) se cargue en producción.
    if base == "clima" and UBICACIONES_PRUEBA is not None:
        raise SystemExit("Modo prueba activo: no se carga en la base de producción (clima).")

    # duckdb toma MOTHERDUCK_TOKEN del entorno (load_dotenv ya lo cargó),
    # así el token no queda dentro del string de conexión.
    pipeline = dlt.pipeline(
        pipeline_name="clima_historico",
        destination=dlt.destinations.motherduck(credentials=f"md:{base}"),
        dataset_name="raw",
    )

    if UBICACIONES_PRUEBA is not None:
        print(f"MODO PRUEBA: ubicaciones {UBICACIONES_PRUEBA}, {FECHA_INICIO} a {FECHA_FIN}, base {base}")

    info = pipeline.run(
        historico_diario(FECHA_INICIO, FECHA_FIN, location_ids=UBICACIONES_PRUEBA)
    )
    print(info)


if __name__ == "__main__":
    main()