from datetime import date, datetime

from pydantic import BaseModel, Field, FiniteFloat


class WeatherValues(BaseModel):
    temperature_c: FiniteFloat = Field(ge=-100, le=100)
    precipitation_mm: FiniteFloat = Field(ge=0, le=3.4e38)
    wind_speed_kmh: FiniteFloat = Field(ge=0, le=3.4e38)
    cloud_cover_pct: int = Field(ge=0, le=100)


class WeatherRecord(WeatherValues):
    recorded_at: datetime


class CurrentWeather(WeatherRecord):
    location_id: int
    name: str


class ForecastDay(WeatherValues):
    date: date


class WeatherForecast(BaseModel):
    location_id: int
    name: str
    days: int
    forecast: list[ForecastDay]


class WeatherHistory(BaseModel):
    location_id: int
    date_from: date | None
    date_to: date | None
    records: list[WeatherRecord]


class WeatherComparison(BaseModel):
    items: list[CurrentWeather]
