from pydantic import BaseModel, Field, HttpUrl


class TargetCreateModel(BaseModel):
    name: str = Field(min_length=1, max_length=500)
    url: HttpUrl = Field(min_length=10, max_length=3600)
    interval_seconds: int | None  = Field(default=None, ge=5)
    enabled: bool | None = None