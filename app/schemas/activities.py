from pydantic import BaseModel, Field


class ActivityProfileCreate(BaseModel):
    user_id: int = Field(gt=0)
    name: str
    min_temp_c: float
    max_temp_c: float
    max_precipitation_mm: float = Field(default=0.0, ge=0)
    max_wind_speed_kmh: float = Field(ge=0)
    max_cloud_cover_pct: int | None = Field(default=None, ge=0, le=100)