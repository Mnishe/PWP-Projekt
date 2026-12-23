from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


MAX_ID = 2_147_483_647
PositiveId = Annotated[int, Field(gt=0, le=MAX_ID)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
