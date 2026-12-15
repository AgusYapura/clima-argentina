"""
Lista ÚNICA de variables diarias que se piden a la Historical Weather API de Open-Meteo.

La ingesta (dlt) la importa desde acá. 
"""
# Se agrupan solo para que se lea mejor.
TEMPERATURA = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "apparent_temperature_max",  # sensación térmica
    "apparent_temperature_min",
    "dew_point_2m_mean",  # punto de rocío
]

LLUVIA = [
    "precipitation_sum",
    "rain_sum",
    "precipitation_hours",
]

VIENTO = [
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
    "wind_direction_10m_dominant",
]

SOL_Y_ATMOSFERA = [
    "sunrise",  # llega como texto ISO 8601: convertir a timestamp en staging
    "sunset",  # ídem
    "daylight_duration",  # llega en SEGUNDOS: pasar a horas en staging
    "sunshine_duration",  # llega en SEGUNDOS: pasar a horas en staging
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
    "relative_humidity_2m_mean",
    "surface_pressure_mean",  # presión en superficie (depende de la altura)
    "pressure_msl_mean",  # presión a nivel del mar (solo hace falta si se comparan ubicaciones)
    "cloud_cover_mean",
    "weather_code",  # código WMO: se traduce con un seed en dbt
]

# La lista que usa la ingesta: 23 variables.
VARIABLES_DIARIAS = TEMPERATURA + LLUVIA + VIENTO + SOL_Y_ATMOSFERA

def variables_como_texto() -> str:
    """La API pide las variables en un solo texto (temperature_2m_max,temperature_2m_min,...)."""
    return ",".join(VARIABLES_DIARIAS)
