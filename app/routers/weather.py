# # ---------------------------------------------------------------------------
# # Pogoda, prognoza, historia i porownywanie lokalizacji
# # ---------------------------------------------------------------------------


from datetime import UTC, datetime, timedelta, date
from fastapi import APIRouter, HTTPException, Query

from app.services.sample_data import SAMPLE_LOCATIONS, SAMPLE_WEATHER

router = APIRouter(prefix='/api/v1/weather', tags=['Weather'])

@router.get('/current')
def get_current_weather(location_id: int = Query(..., gt=0)):
    loc = SAMPLE_LOCATIONS.get(location_id)
    if loc is None:
        raise HTTPException(status_code=404, detail='Nie znaleziono lokacji.')
    return {
        'location_id': location_id,
        'name': loc['name'],
        'recorded_at': datetime.now(UTC).isoformat(),
        **SAMPLE_WEATHER[location_id]
    }

@router.get("/forecast")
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


@router.get("/history")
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


@router.get("/compare")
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
