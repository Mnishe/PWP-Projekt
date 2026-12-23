from pydantic import BaseModel, Field


class FavoriteCreate(BaseModel):
    user_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    custom_label: str | None = None