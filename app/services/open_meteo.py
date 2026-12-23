from collections import defaultdict
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from statistics import mean
from typing import Annotated

import httpx
from fastapi import Depends, HTTPException
from pydantic import ValidationError

from app.schemas.locations import Location, LocationFields
from app.schemas.weather import CurrentWeather, ForecastDay, WeatherValues


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
VARIABLES = ("temperature_2m", "precipitation", "wind_speed_10m", "cloud_cover")


def upstream_error() -> HTTPException:
    return HTTPException(status_code=502, detail="Open-Meteo nie zwróciło poprawnych danych.")


def weather_values(temperature, precipitation, wind_speed, cloud_cover) -> WeatherValues:
    return WeatherValues(
        temperature_c=temperature,
        precipitation_mm=precipitation,
        wind_speed_kmh=wind_speed,
        cloud_cover_pct=cloud_cover,
    )


class OpenMeteo:
    def __init__(self, client: httpx.Client):
        self.client = client

    def request(self, url: str, **params):
        try:
            response = self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise upstream_error() from error

    def search(self, name: str) -> list[LocationFields]:
        data = self.request(GEOCODING_URL, name=name, count=10, language="pl")
        try:
            return [
                LocationFields.model_validate(item)
                for item in data.get("results", [])
                if item.get("country_code")
            ]
        except (AttributeError, TypeError, ValidationError) as error:
            raise upstream_error() from error

    def weather(self, locations: list[Location], **params):
        return self.request(
            FORECAST_URL,
            latitude=",".join(str(item.latitude) for item in locations),
            longitude=",".join(str(item.longitude) for item in locations),
            timezone="UTC",
            temperature_unit="celsius",
            wind_speed_unit="kmh",
            precipitation_unit="mm",
            **params,
        )

    def current(self, locations: list[Location]) -> list[CurrentWeather]:
        data = self.weather(locations, current=",".join(VARIABLES), forecast_days=1)
        try:
            responses = [data] if isinstance(data, dict) else data
            records = []
            for location, response in zip(locations, responses, strict=True):
                values = response["current"]
                recorded_at = datetime.fromisoformat(values["time"]).replace(tzinfo=UTC)
                measures = weather_values(*(values[variable] for variable in VARIABLES))
                records.append(CurrentWeather(
                    location_id=location.id, name=location.name,
                    recorded_at=recorded_at, **measures.model_dump(),
                ))
            return records
        except (KeyError, TypeError, ValueError) as error:
            raise upstream_error() from error

    def forecast(self, location: Location, days: int) -> list[ForecastDay]:
        data = self.weather([location], hourly=",".join(VARIABLES), forecast_days=days)
        try:
            hourly = data["hourly"]
            by_date = defaultdict(list)
            for timestamp, *values in zip(
                hourly["time"], *(hourly[variable] for variable in VARIABLES), strict=True
            ):
                day = datetime.fromisoformat(timestamp).date()
                by_date[day].append(weather_values(*values))

            ordered_days = sorted(by_date)
            if len(ordered_days) != days or ordered_days != [
                ordered_days[0] + timedelta(days=index) for index in range(days)
            ] or any(len(values) != 24 for values in by_date.values()):
                raise ValueError("Niepełne dane godzinowe.")

            return [
                ForecastDay(
                    date=day,
                    temperature_c=round(mean(row.temperature_c for row in by_date[day]), 1),
                    precipitation_mm=round(sum(row.precipitation_mm for row in by_date[day]), 1),
                    wind_speed_kmh=max(row.wind_speed_kmh for row in by_date[day]),
                    cloud_cover_pct=round(mean(row.cloud_cover_pct for row in by_date[day])),
                )
                for day in ordered_days
            ]
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            raise upstream_error() from error


def get_open_meteo() -> Iterator[OpenMeteo]:
    with httpx.Client(timeout=8.0) as client:
        yield OpenMeteo(client)


WeatherProvider = Annotated[OpenMeteo, Depends(get_open_meteo)]
