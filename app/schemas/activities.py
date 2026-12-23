from typing import Annotated, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.schemas.common import InputModel, PositiveId


class ActivityProfileCreate(InputModel):
    user_id: PositiveId
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    min_temp_c: float = Field(ge=-100, le=100)
    max_temp_c: float = Field(ge=-100, le=100)
    max_precipitation_mm: float = Field(default=0.0, ge=0, le=3.4e38)
    max_wind_speed_kmh: float = Field(ge=0, le=3.4e38)
    max_cloud_cover_pct: int | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def check_temperature_range(self) -> Self:
        if self.min_temp_c > self.max_temp_c:
            raise ValueError("min_temp_c musi być mniejsze lub równe max_temp_c.")
        return self


class ActivityProfile(ActivityProfileCreate):
    id: int


class Activities(BaseModel):
    user_id: int
    activities: list[ActivityProfile]
