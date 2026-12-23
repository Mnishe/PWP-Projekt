from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.database import Database
from app.services.sample_data import SAMPLE_LOCATIONS, SAMPLE_WEATHER


router = APIRouter(prefix="/api/v1/weather", tags=["Weather"])
MAX_LOCATION_ID = 2_147_483_647
LocationId = Annotated[int, Query(gt=0, le=MAX_LOCATION_ID)]
SAMPLE_BY_COORDINATES = {
    (location["latitude"], location["longitude"]): SAMPLE_WEATHER[sample_id]
    for sample_id, location in SAMPLE_LOCATIONS.items()
}


def get_locations(db: Database, ids: list[int]) -> list[dict]:
    rows = db.execute(
        "SELECT id, name, latitude, longitude FROM locations WHERE id = ANY(%s)",
        (ids,),
    ).fetchall()
    by_id = {row["id"]: row for row in rows}
    for location_id in ids:
        if location_id not in by_id:
            raise HTTPException(status_code=404, detail=f"Nie znaleziono lokalizacji o ID {location_id}.")
    return [by_id[location_id] for location_id in ids]


def sample_weather(location: dict) -> dict:
    sample = SAMPLE_BY_COORDINATES.get((location["latitude"], location["longitude"]))
    if sample is None:
        raise HTTPException(status_code=404, detail="Brak danych przykładowych dla tej lokalizacji.")
    return sample


@router.get("/current")
def get_current_weather(location_id: LocationId, db: Database):
    location = get_locations(db, [location_id])[0]
    values = sample_weather(location)
    recorded_at = datetime.now(UTC).replace(microsecond=0)
    db.execute(
        """
        INSERT INTO weather_records (
            location_id, recorded_at, temperature_c, precipitation_mm,
            wind_speed_kmh, cloud_cover_pct, source
        ) VALUES (
            %(location_id)s, %(recorded_at)s, %(temperature_c)s, %(precipitation_mm)s,
            %(wind_speed_kmh)s, %(cloud_cover_pct)s, 'sample'
        )
        ON CONFLICT (location_id, recorded_at, is_forecast) DO NOTHING
        """,
        {"location_id": location_id, "recorded_at": recorded_at.replace(tzinfo=None), **values},
    )
    return {
        "location_id": location_id,
        "name": location["name"],
        "recorded_at": recorded_at.isoformat(),
        "source": "sample",
        **values,
    }


@router.get("/forecast")
def get_forecast(location_id: LocationId, db: Database, days: int = Query(7, ge=1, le=14)):
    location = get_locations(db, [location_id])[0]
    base = sample_weather(location)
    now = datetime.now(UTC)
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
    return {"location_id": location_id, "name": location["name"], "days": days, "forecast": items}


@router.get("/history")
def get_history(
    location_id: LocationId,
    db: Database,
    date_from: date | None = None,
    date_to: date | None = None,
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from musi być wcześniejsze lub równe date_to.")
    get_locations(db, [location_id])
    records = db.execute(
        """
        SELECT recorded_at, temperature_c, precipitation_mm, wind_speed_kmh, cloud_cover_pct, source
        FROM weather_records
        WHERE location_id = %(id)s AND NOT is_forecast
            AND (%(start)s::date IS NULL OR recorded_at >= %(start)s::date)
            AND (%(end)s::date IS NULL OR recorded_at < %(end)s::date + INTERVAL '1 day')
        ORDER BY recorded_at
        """,
        {"id": location_id, "start": date_from, "end": date_to},
    ).fetchall()
    for record in records:
        record["recorded_at"] = record["recorded_at"].replace(tzinfo=UTC).isoformat()
    return {"location_id": location_id, "date_from": date_from, "date_to": date_to, "records": records}


@router.get("/compare")
def compare_locations(db: Database, location_ids: str = Query(..., description="ID po przecinku, np. 1,2")):
    try:
        ids = [int(item.strip()) for item in location_ids.split(",") if item.strip()]
    except ValueError as error:
        raise HTTPException(status_code=422, detail="location_ids musi zawierać liczby całkowite.") from error
    if not ids or any(not 1 <= item <= MAX_LOCATION_ID for item in ids):
        raise HTTPException(status_code=422, detail="Podaj co najmniej jedno prawidłowe ID lokalizacji.")
    return {
        "items": [
            {"location_id": location["id"], "name": location["name"], **sample_weather(location)}
            for location in get_locations(db, ids)
        ]
    }
