from datetime import UTC, date, datetime, timedelta

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(
    title="WeatherWise API",
    description="Podstawowy szkielet API do analizy pogody i planowania aktywnosci (Etap 1).",
    version="0.1.0",
)


# ---------------------------------------------------------------------------
# Proste schematy danych (Pydantic)
# ---------------------------------------------------------------------------

class AuthCredentials(BaseModel):
    email: str
    password: str = Field(min_length=6)


class FavoriteCreate(BaseModel):
    user_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    custom_label: str | None = None


class ActivityProfileCreate(BaseModel):
    user_id: int = Field(gt=0)
    name: str
    min_temp_c: float
    max_temp_c: float
    max_precipitation_mm: float = Field(default=0.0, ge=0)
    max_wind_speed_kmh: float = Field(ge=0)
    max_cloud_cover_pct: int | None = Field(default=None, ge=0, le=100)


class ReportCreate(BaseModel):
    user_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    date_from: date
    date_to: date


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


# ---------------------------------------------------------------------------
# Endpointy systemowe
# ---------------------------------------------------------------------------

@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "weatherwise-api"}


# ---------------------------------------------------------------------------
# Autoryzacja (szkielety pod tabele users)
# ---------------------------------------------------------------------------

@app.post("/api/v1/auth/register", status_code=201, tags=["Auth"])
def register(payload: AuthCredentials):
    return {"message": "Uzytkownik zarejestrowany (stub).", "email": payload.email}


@app.post("/api/v1/auth/login", tags=["Auth"])
def login(payload: AuthCredentials):
    return {"access_token": "stub-token", "token_type": "bearer", "email": payload.email}


# ---------------------------------------------------------------------------
# Lokalizacje i ulubione
# ---------------------------------------------------------------------------

@app.get("/api/v1/locations/search", tags=["Locations"])
def search_locations(q: str = Query(..., min_length=2, description="Nazwa miejscowosci")):
    needle = q.lower()
    return [loc for loc in SAMPLE_LOCATIONS.values() if needle in loc["name"].lower()]


@app.get("/api/v1/locations/favorites", tags=["Locations"])
def get_favorites(user_id: int = Query(..., gt=0)):
    return {
        "user_id": user_id,
        "favorites": [
            {"location_id": 1, "name": "Lublin", "custom_label": "Dom"},
        ],
    }


@app.post("/api/v1/locations/favorites", status_code=201, tags=["Locations"])
def add_favorite(payload: FavoriteCreate):
    return {"message": "Dodano lokalizacje do ulubionych (stub).", "data": payload}


@app.delete("/api/v1/locations/favorites/{location_id}", tags=["Locations"])
def delete_favorite(location_id: int, user_id: int = Query(..., gt=0)):
    return {"message": "Usunieto lokalizacje z ulubionych (stub).", "location_id": location_id, "user_id": user_id}


# ---------------------------------------------------------------------------
# Pogoda, prognoza, historia i porownywanie lokalizacji
# ---------------------------------------------------------------------------

@app.get("/api/v1/weather/current", tags=["Weather"])
def get_current_weather(location_id: int = Query(..., gt=0)):
    loc = SAMPLE_LOCATIONS.get(location_id)
    if loc is None:
        raise HTTPException(status_code=404, detail="Nie znaleziono lokalizacji.")
    return {
        "location_id": location_id,
        "name": loc["name"],
        "recorded_at": datetime.now(UTC).isoformat(),
        **SAMPLE_WEATHER[location_id],
    }


@app.get("/api/v1/weather/forecast", tags=["Weather"])
def get_forecast(location_id: int = Query(..., gt=0), days: int = Query(7, ge=1, le=14)):
    loc = SAMPLE_LOCATIONS.get(location_id)
    if loc is None:
        raise HTTPException(status_code=404, detail="Nie znaleziono lokalizacji.")
    base = SAMPLE_WEATHER[location_id]
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    items = [
        {
            "date": (now + timedelta(days=i)).date().isoformat(),
            "temperature_c": round(base["temperature_c"] + (i % 3) * 0.8, 1),
            "precipitation_mm": round(base["precipitation_mm"] + (0.2 if i % 4 == 0 else 0.0), 1),
            "wind_speed_kmh": round(base["wind_speed_kmh"] + (i % 3), 1),
            "cloud_cover_pct": max(0, min(100, base["cloud_cover_pct"] - (i % 3) * 10)),
        }
        for i in range(days)
    ]
    return {"location_id": location_id, "name": loc["name"], "days": days, "forecast": items}


@app.get("/api/v1/weather/history", tags=["Weather"])
def get_history(
    location_id: int = Query(..., gt=0),
    date_from: date | None = None,
    date_to: date | None = None,
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from nie moze byc pozniejsze niz date_to.")
    return {
        "location_id": location_id,
        "date_from": date_from,
        "date_to": date_to,
        "records": [],
        "note": "Docelowo odczyt z tabeli weather_records (is_forecast = FALSE).",
    }


@app.get("/api/v1/weather/compare", tags=["Weather"])
def compare_locations(location_ids: str = Query(..., description="ID po przecinku, np. 1,2,3")):
    try:
        ids = [int(x.strip()) for x in location_ids.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="location_ids musi zawierac liczby calkowite.") from exc

    if not ids:
        raise HTTPException(status_code=422, detail="Podaj co najmniej jedno ID lokalizacji.")

    items = []
    for loc_id in ids:
        loc = SAMPLE_LOCATIONS.get(loc_id)
        if loc is None:
            raise HTTPException(status_code=404, detail=f"Nie znaleziono lokalizacji o ID {loc_id}.")
        items.append({"location_id": loc_id, "name": loc["name"], **SAMPLE_WEATHER[loc_id]})
    return {"items": items}


# ---------------------------------------------------------------------------
# Aktywnosci i rekomendacje
# ---------------------------------------------------------------------------

@app.get("/api/v1/activities", tags=["Activities"])
def list_activities(user_id: int = Query(..., gt=0)):
    return {
        "user_id": user_id,
        "activities": [
            {
                "id": 1,
                "name": "Bieganie",
                "min_temp_c": 2.0,
                "max_temp_c": 22.0,
                "max_precipitation_mm": 0.5,
                "max_wind_speed_kmh": 20.0,
                "max_cloud_cover_pct": 90,
            }
        ],
    }


@app.post("/api/v1/activities", status_code=201, tags=["Activities"])
def create_activity(payload: ActivityProfileCreate):
    if payload.min_temp_c > payload.max_temp_c:
        raise HTTPException(status_code=422, detail="min_temp_c nie moze byc wieksze niz max_temp_c.")
    return {"message": "Utworzono profil aktywnosci (stub).", "data": payload}


@app.delete("/api/v1/activities/{activity_id}", tags=["Activities"])
def delete_activity(activity_id: int):
    return {"message": "Usunieto profil aktywnosci (stub).", "activity_id": activity_id}


@app.get("/api/v1/recommendations", tags=["Recommendations"])
def get_recommendations(location_id: int = Query(..., gt=0), activity_id: int = Query(..., gt=0)):
    return {
        "location_id": location_id,
        "activity_id": activity_id,
        "status": "akceptowalne",
        "reason": "Przykladowa rekomendacja (stub) - docelowo na podstawie prognozy i profilu z DB.",
    }


# ---------------------------------------------------------------------------
# Raporty i Data Science
# ---------------------------------------------------------------------------

@app.post("/api/v1/reports", status_code=201, tags=["Reports"])
def create_report(payload: ReportCreate):
    if payload.date_from > payload.date_to:
        raise HTTPException(status_code=422, detail="date_from nie moze byc pozniejsze niz date_to.")
    return {"message": "Wygenerowano raport pogodowy (stub).", "data": payload}


@app.get("/api/v1/reports/{report_id}", tags=["Reports"])
def get_report(report_id: int):
    return {
        "report_id": report_id,
        "summary": {
            "avg_temp_c": 0.4,
            "total_precipitation_mm": 1.2,
            "avg_wind_speed_kmh": 13.5,
        },
        "note": "Przykladowy raport (stub).",
    }


@app.get("/api/v1/analytics/trends", tags=["Analytics (DS)"])
def get_trends(location_id: int = Query(..., gt=0), days: int = Query(30, ge=7, le=365)):
    return {
        "location_id": location_id,
        "days": days,
        "trend": "brak danych historycznych (stub)",
        "note": "Docelowo analiza trendow na podstawie tabeli weather_records.",
    }


@app.get("/api/v1/analytics/predict", tags=["Analytics (DS)"])
def predict_parameter(
    location_id: int = Query(..., gt=0),
    param: str = Query("temperature_c"),
    days: int = Query(3, ge=1, le=7),
):
    return {
        "location_id": location_id,
        "parameter": param,
        "days": days,
        "experimental": True,
        "predictions": [],
        "note": "Eksperymentalna prognoza analityczna (stub pod model Data Science).",
    }
