from datetime import UTC, date, datetime, time
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.database import Database
from app.schemas.common import MAX_ID
from app.schemas.locations import Location
from app.schemas.weather import CurrentWeather, WeatherComparison, WeatherForecast, WeatherHistory, WeatherValues
from app.services.open_meteo import WeatherProvider


router = APIRouter(prefix="/api/v1/weather", tags=["Weather"])
LocationId = Annotated[int, Query(gt=0, le=MAX_ID)]


def get_locations(db: Database, ids: list[int]) -> list[Location]:
    rows = db.execute(
        "SELECT id, name, country_code, latitude, longitude, timezone FROM locations WHERE id = ANY(%s)",
        (ids,),
    ).fetchall()
    locations = {row["id"]: Location.model_validate(row) for row in rows}
    missing = [location_id for location_id in ids if location_id not in locations]
    if missing:
        raise HTTPException(status_code=404, detail=f"Nie znaleziono lokalizacji o ID {missing[0]}.")
    return [locations[location_id] for location_id in ids]


def save_record(db: Database, location_id: int, recorded_at: datetime, values: WeatherValues,
                *, is_forecast: bool = False):
    db.execute(
        """
        INSERT INTO weather_records (
            location_id, recorded_at, is_forecast, temperature_c,
            precipitation_mm, wind_speed_kmh, cloud_cover_pct
        ) VALUES (
            %(location_id)s, %(recorded_at)s, %(is_forecast)s, %(temperature_c)s,
            %(precipitation_mm)s, %(wind_speed_kmh)s, %(cloud_cover_pct)s
        ) ON CONFLICT (location_id, recorded_at, is_forecast) DO UPDATE SET
            temperature_c = EXCLUDED.temperature_c,
            precipitation_mm = EXCLUDED.precipitation_mm,
            wind_speed_kmh = EXCLUDED.wind_speed_kmh,
            cloud_cover_pct = EXCLUDED.cloud_cover_pct,
            fetched_at = CURRENT_TIMESTAMP
        """,
        {
            **values.model_dump(),
            "location_id": location_id,
            "recorded_at": recorded_at,
            "is_forecast": is_forecast,
        },
    )


@router.get("/current", response_model=CurrentWeather)
def get_current_weather(location_id: LocationId, db: Database, provider: WeatherProvider):
    locations = get_locations(db, [location_id])
    record = provider.current(locations)[0]
    save_record(db, location_id, record.recorded_at.astimezone(UTC).replace(tzinfo=None), record)
    return record


@router.get("/forecast", response_model=WeatherForecast)
def get_forecast(location_id: LocationId, db: Database, provider: WeatherProvider,
                 days: Annotated[int, Query(ge=1, le=14)] = 7):
    location = get_locations(db, [location_id])[0]
    forecast = provider.forecast(location, days)
    for day in forecast:
        save_record(db, location_id, datetime.combine(day.date, time.min), day, is_forecast=True)
    return {"location_id": location_id, "name": location.name, "days": days, "forecast": forecast}


@router.get("/history", response_model=WeatherHistory)
def get_history(location_id: LocationId, db: Database,
                date_from: date | None = None, date_to: date | None = None):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from musi być wcześniejsze lub równe date_to.")
    get_locations(db, [location_id])
    records = db.execute(
        """
        SELECT recorded_at, temperature_c, precipitation_mm, wind_speed_kmh, cloud_cover_pct
        FROM weather_records
        WHERE location_id = %(id)s AND NOT is_forecast
            AND (%(start)s::date IS NULL OR recorded_at >= %(start)s::date)
            AND (%(end)s::date IS NULL OR recorded_at < %(end)s::date + INTERVAL '1 day')
        ORDER BY recorded_at
        """,
        {"id": location_id, "start": date_from, "end": date_to},
    ).fetchall()
    for record in records:
        record["recorded_at"] = record["recorded_at"].replace(tzinfo=UTC)
    return {"location_id": location_id, "date_from": date_from, "date_to": date_to, "records": records}


@router.get("/compare", response_model=WeatherComparison)
def compare_locations(location_ids: Annotated[str, Query(max_length=120, examples=["1,2"])],
                      db: Database, provider: WeatherProvider):
    try:
        ids = [int(item.strip()) for item in location_ids.split(",")]
    except ValueError as error:
        raise HTTPException(status_code=422, detail="Podaj identyfikatory liczbowe po przecinku.") from error
    if not 1 <= len(ids) <= 10 or len(ids) != len(set(ids)) or any(not 1 <= item <= MAX_ID for item in ids):
        raise HTTPException(status_code=422, detail="Podaj od 1 do 10 różnych, dodatnich identyfikatorów.")

    locations = get_locations(db, ids)
    records = provider.current(locations)
    for record in sorted(records, key=lambda item: item.location_id):
        save_record(
            db, record.location_id, record.recorded_at.astimezone(UTC).replace(tzinfo=None), record
        )
    return {"items": records}
