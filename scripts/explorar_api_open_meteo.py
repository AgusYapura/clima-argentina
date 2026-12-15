"""
Objetivo: ver cómo responde la API, qué variables diarias existen de verdad
y cuánto "cupo" gasta un pedido.

Prueba con La Plata (capital de Buenos Aires) y el año 2024 completo.

Correr desde la raíz del repo:
    uv run python scripts/explorar_api_open_meteo.py
"""

import requests

URL = "https://archive-api.open-meteo.com/v1/archive"

# La Plata (capital de Buenos Aires). Copiá lat/lon de tu dbt/seeds/capitales.csv
LATITUD, LONGITUD = -34.92, -57.95

# 2024 completo = 366 días. 
FECHA_INICIO, FECHA_FIN = "2024-01-01", "2024-12-31"

# Variables que el plan da por seguras.
VARIABLES_BASE = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "apparent_temperature_max",
    "apparent_temperature_min",
    "precipitation_sum",
    "rain_sum",
    "precipitation_hours",
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
    "wind_direction_10m_dominant",
    "sunrise",
    "sunset",
    "daylight_duration",
    "sunshine_duration",
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
    "weather_code",
]

# ¿existen como DIARIAS?
# Van en un pedido aparte: si la API rechaza alguna, el pedido base no se pierde y sabemos en cuál falló.
VARIABLES_A_VERIFICAR = [
    "relative_humidity_2m_mean",
    "surface_pressure_mean",
    "pressure_msl_mean",  # presión a nivel del mar (solo hace falta si se comparan ubicaciones)
    "cloud_cover_mean",
    "dew_point_2m_mean",
]

def pedir_datos_diarios(variables):
    """Hace UN pedido a la API y devuelve el JSON (o None si falló)."""
    parametros = {
        "latitude": LATITUD,
        "longitude": LONGITUD,
        "start_date": FECHA_INICIO,
        "end_date": FECHA_FIN,
        "timezone": "America/Argentina/Buenos_Aires",
        "daily": ",".join(variables),  # la API pide las variables en un solo texto, separadas por coma
    }
    respuesta = requests.get(URL, params=parametros, timeout=60)
    print(f"  -> HTTP {respuesta.status_code}")

    if respuesta.status_code == 429:
        print("  Error 429: demasiados pedidos. Esperá unos minutos y volve a probar.")
        return None
    if respuesta.status_code != 200:
        # Open-Meteo explica el motivo en el cuerpo de la respuesta.
        print("  La API rechazó el pedido:", respuesta.text[:500])
        return None
    return respuesta.json()


def imprimir_resumen_variables(datos, variables):
    """Imprime, por variable: unidad, cuántos valores hay, cuántos son null y un ejemplo."""
    diario = datos["daily"]  # dict: {"time": [...], "variable": [...], ...}
    unidades = datos["daily_units"]
    dias = len(diario["time"])
    print(f"  Días devueltos: {dias} (esperado: 366)")
    print(f"  Primer día: {diario['time'][0]} | último día: {diario['time'][-1]}")
    print(f"  {'variable':32} {'unidad':8} {'nulls':>6}  ejemplo (primeros 3)")
    for nombre in variables:
        if nombre not in diario:
            print(f"  {nombre:32} NO VINO en la respuesta")
            continue
        valores = diario[nombre]
        nulos = sum(1 for v in valores if v is None)
        print(f"  {nombre:32} {unidades.get(nombre, '?'):8} {nulos:>6}  {valores[:3]}")


def costo_estimado(cantidad_variables, dias=366, ubicaciones=1):
    """
    Fórmula del plan: ubicaciones x (días/14) x (variables/10).
    Open-Meteo no cuenta cada pedido como 1: lo hace "pesar" más cuanto más
    grande es. Cada 14 días de datos suman 1, y cada 10 variables suman 1.
    """
    return ubicaciones * (dias / 14) * (cantidad_variables / 10)


def main():
    print("=== Pedido 1: variables base ===")
    base = pedir_datos_diarios(VARIABLES_BASE)
    if base:
        imprimir_resumen_variables(base, VARIABLES_BASE)
        print("\n  Metadatos de la respuesta:")
        for clave in ("latitude", "longitude", "elevation", "timezone", "generationtime_ms"):
            print(f"    {clave}: {base.get(clave)}")

    print("\n=== Pedido 2: variables a verificar (humedad, presión, nubosidad, rocío) ===")
    extra = pedir_datos_diarios(VARIABLES_A_VERIFICAR)
    if extra:
        imprimir_resumen_variables(extra, VARIABLES_A_VERIFICAR)
    else:
        print("  Si falló: probá de a una variable para ver cuál no existe como diaria.")
        print("  Las que no existan se derivan del dato horario (parámetro 'hourly').")

    print("\n=== Costo estimado (fórmula del plan) ===")
    n = len(VARIABLES_BASE) + len(VARIABLES_A_VERIFICAR)
    una_ciudad_un_anio = costo_estimado(n)
    una_ciudad_desde_1991 = costo_estimado(n, dias=35 * 365 + 330)
    print(f"  {n} variables, 1 ciudad, 1 año:         ~{una_ciudad_un_anio:.0f}")
    print(f"  {n} variables, 1 ciudad, desde 1991:    ~{una_ciudad_desde_1991:.0f}")
    print(f"  {n} variables, 24 ciudades, desde 1991: ~{una_ciudad_desde_1991 * 24:.0f}")
    print("  Cupo diario de Open-Meteo: 10.000 (estimado).")


if __name__ == "__main__":
    main()
