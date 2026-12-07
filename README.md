# Clima de Argentina

Pipeline de datos climáticos de las 24 capitales de Argentina: ingesta, transformación con tests, orquestación y un dashboard en Power BI.

**Flujo:** Open-Meteo → dlt → MotherDuck → dbt → Dagster → GitHub Actions → Power BI.

**Datos:** Open-Meteo.com. El histórico es reanálisis ERA5, que combina observaciones con modelos; no son mediciones directas de estaciones meteorológicas.