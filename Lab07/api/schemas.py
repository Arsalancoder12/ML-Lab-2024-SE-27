"""Describes the car details the API accepts and returns."""
from typing import List, Optional

from pydantic import BaseModel, Field


class CarRequest(BaseModel):
    model: str = Field(..., examples=["Civic"])
    year: int = Field(..., ge=1990, le=2026, examples=[2016])
    km: float = Field(..., gt=0, le=2_000_000, examples=[60000])
    fuel: str = Field(..., examples=["Petrol"])


class PredictionResponse(BaseModel):
    estimate_lakh: float
    estimate_pkr: int
    currency: str = "PKR"
    range_lakh: List[float]          # [low, high] = estimate +/- typical test error (MAE)
    warnings: List[str] = []
    warning: Optional[str] = None
