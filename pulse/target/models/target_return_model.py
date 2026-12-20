from pydantic import BaseModel

class TargetReturnModel(BaseModel):
    id: int
    name: str
    url: str
    enabled: bool