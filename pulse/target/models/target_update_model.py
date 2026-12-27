from pydantic import BaseModel, Field, model_validator


class TargetUpdateModel(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=500)
    interval_seconds: int | None = Field(default=None, ge=10, le=3600)
    enabled: bool | None = None

    @model_validator(mode="after")
    def check_at_least_one_field(self) -> "TargetUpdateModel":
        if self.name is None and self.interval_seconds is None and self.enabled is None:
            raise ValueError("At least one field must be provided for update")
        return self
