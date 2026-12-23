from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import InputModel, PositiveId


class LocationFields(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    country_code: str = Field(pattern=r"^[A-Z]{2}$")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)


class Location(LocationFields):
    id: int


class FavoriteCreate(InputModel):
    user_id: PositiveId
    location_id: PositiveId
    custom_label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None


class Favorite(BaseModel):
    location_id: int
    name: str
    custom_label: str | None


class Favorites(BaseModel):
    user_id: int
    favorites: list[Favorite]
