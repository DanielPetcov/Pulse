from pydantic import BaseModel, Field, HttpUrl


class TargetCreateModel(BaseModel):
    name: str = Field(min_length=1, max_length=500)
    url: HttpUrl
    interval_seconds: int | None = Field(default=None, ge=10, le=3600)
    enabled: bool | None = None
