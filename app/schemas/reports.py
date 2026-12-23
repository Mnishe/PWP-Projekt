from pydantic import BaseModel, Field
from datetime import date


class ReportCreate(BaseModel):
    user_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    date_from: date
    date_to: date


class ReportSummary(BaseModel):
    avg_temp_c: float
    total_precipitation_mm: float
    avg_wind_speed_kmh: float