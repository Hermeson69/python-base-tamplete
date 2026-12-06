from pydantic import BaseModel, Field


class HealthResponseSchema(BaseModel):
    status: str = Field(examples=["ok"])
    redis: str = Field(examples=["ok"])
    timestamp: str = Field(examples=["2026-12-01T12:00:00+00:00"])
    uptime: float = Field(examples=[12.345])
    environment: str = Field(examples=["development"])
