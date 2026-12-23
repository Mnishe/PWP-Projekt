# ---------------------------------------------------------------------------
# Przykladowe dane tymczasowe (zanim podepniemy PostgreSQL i Open-Meteo)
# ---------------------------------------------------------------------------

SAMPLE_LOCATIONS = {
    1: {"id": 1, "name": "Lublin", "country_code": "PL", "latitude": 51.2465, "longitude": 22.5684},
    2: {"id": 2, "name": "Krakow", "country_code": "PL", "latitude": 50.0647, "longitude": 19.9450},
    3: {"id": 3, "name": "Gdansk", "country_code": "PL", "latitude": 54.3520, "longitude": 18.6466},
}

SAMPLE_WEATHER = {
    1: {"temperature_c": -1.5, "precipitation_mm": 0.0, "wind_speed_kmh": 14.0, "cloud_cover_pct": 70},
    2: {"temperature_c": 1.2, "precipitation_mm": 0.4, "wind_speed_kmh": 9.0, "cloud_cover_pct": 90},
    3: {"temperature_c": 0.5, "precipitation_mm": 0.1, "wind_speed_kmh": 21.0, "cloud_cover_pct": 80},
}

