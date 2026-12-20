from pydantic import BaseModel, Field, HttpUrl

class TargetCreateModel(BaseModel):
    name: str = Field(min_length=1)
    url: HttpUrl 
    interval_seconds: int | None  = Field(default=None, ge=5)
    enabled: bool | None = None