from datetime import date

from pydantic import BaseModel, ConfigDict


class RateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    base: str
    target: str
    rate: float
    rate_date: date


class StatsOut(BaseModel):
    base: str
    target: str
    samples: int
    min_rate: float
    max_rate: float
    avg_rate: float
