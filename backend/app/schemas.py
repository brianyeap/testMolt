from __future__ import annotations

from pydantic import BaseModel, Field


class ObservationIn(BaseModel):
    month: str = Field(..., description="YYYY-MM")
    value: float


class SeriesCreateIn(BaseModel):
    name: str | None = "Raw Material"
    unit: str | None = "units"
    observations: list[ObservationIn]


class SeriesCreateOut(BaseModel):
    seriesId: str
    count: int


class SeriesOut(BaseModel):
    id: str
    name: str
    unit: str


class ObservationOut(BaseModel):
    month: str
    value: float


class SeriesGetOut(BaseModel):
    series: SeriesOut
    observations: list[ObservationOut]


class AppendIn(BaseModel):
    month: str
    value: float


class AppendOut(BaseModel):
    seriesId: str
    appended: bool
    totalCount: int
    trainedAt: str


class ForecastPoint(BaseModel):
    month: str
    yhat: float
    yhat_lower: float | None = None
    yhat_upper: float | None = None


class BacktestMetrics(BaseModel):
    mape: float | None = None
    mae: float | None = None


class ForecastMetrics(BaseModel):
    modelType: str
    backtest: BacktestMetrics | None = None


class InsightsOut(BaseModel):
    summary: str
    bullets: list[str]
    method: str


class ForecastOut(BaseModel):
    seriesId: str
    horizon: int
    history: list[ObservationOut]
    forecast: list[ForecastPoint]
    metrics: ForecastMetrics
    insights: InsightsOut
