from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import select

from ..core.config import settings
from ..core.db import get_session
from ..models import Series, Observation, ModelArtifact
from ..schemas import (
    SeriesCreateIn,
    SeriesCreateOut,
    SeriesGetOut,
    AppendIn,
    AppendOut,
    ForecastOut,
    ObservationOut,
    SeriesOut,
    ForecastMetrics,
    BacktestMetrics,
    InsightsOut,
)
from ..services.forecast_service import train_model, forecast as do_forecast, metrics_json
from ..services.insights_service import heuristic_insights
from ..utils.dates import parse_month_yyyy_mm, format_month

import pandas as pd

router = APIRouter(prefix="/series", tags=["series"])


def _load_observations(session, series_id: str) -> list[Observation]:
    stmt = select(Observation).where(Observation.series_id == series_id).order_by(Observation.month)
    return list(session.exec(stmt).all())


def _train_and_persist(session, series: Series) -> ModelArtifact:
    obs = _load_observations(session, series.id)
    if len(obs) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 observations to train")

    months = [pd.Timestamp(o.month) for o in obs]
    values = [float(o.value) for o in obs]

    tr = train_model(series.id, months, values, artifact_dir="backend/artifacts")

    # upsert artifact row
    existing = session.exec(select(ModelArtifact).where(ModelArtifact.series_id == series.id)).first()
    if existing:
        existing.model_type = tr.model_type
        existing.artifact_path = tr.artifact_path
        existing.trained_at = dt.datetime.utcnow()
        existing.train_rows = tr.trained_rows
        existing.metrics_json = metrics_json(tr.model_type, tr.backtest)
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing

    ma = ModelArtifact(
        series_id=series.id,
        model_type=tr.model_type,
        artifact_path=tr.artifact_path,
        train_rows=tr.trained_rows,
        metrics_json=metrics_json(tr.model_type, tr.backtest),
    )
    session.add(ma)
    session.commit()
    session.refresh(ma)
    return ma


@router.post("", response_model=SeriesCreateOut)
def create_series(
    payload: SeriesCreateIn,
    overwrite: bool = Query(default=False),
    session=Depends(get_session),
):
    if len(payload.observations) < 1:
        raise HTTPException(status_code=400, detail="observations required")

    series = Series(name=payload.name or "Raw Material", unit=payload.unit or "units")
    session.add(series)
    session.commit()
    session.refresh(series)

    # insert observations
    for o in payload.observations:
        try:
            month_date = parse_month_yyyy_mm(o.month)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        existing = session.exec(
            select(Observation).where(Observation.series_id == series.id, Observation.month == month_date)
        ).first()
        if existing:
            if not overwrite:
                raise HTTPException(status_code=409, detail=f"month {o.month} already exists")
            existing.value = float(o.value)
            session.add(existing)
        else:
            session.add(Observation(series_id=series.id, month=month_date, value=float(o.value)))

    session.commit()

    # train
    _train_and_persist(session, series)

    obs_count = session.exec(select(Observation).where(Observation.series_id == series.id)).all()
    return SeriesCreateOut(seriesId=series.id, count=len(obs_count))


@router.get("/{series_id}", response_model=SeriesGetOut)
def get_series(series_id: str, session=Depends(get_session)):
    series = session.get(Series, series_id)
    if not series:
        raise HTTPException(status_code=404, detail="series not found")

    obs = _load_observations(session, series_id)

    return SeriesGetOut(
        series=SeriesOut(id=series.id, name=series.name, unit=series.unit),
        observations=[ObservationOut(month=format_month(o.month), value=float(o.value)) for o in obs],
    )


@router.post("/{series_id}/append", response_model=AppendOut)
def append_month(
    series_id: str,
    payload: AppendIn,
    overwrite: bool = Query(default=False),
    session=Depends(get_session),
):
    series = session.get(Series, series_id)
    if not series:
        raise HTTPException(status_code=404, detail="series not found")

    try:
        month_date = parse_month_yyyy_mm(payload.month)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    existing = session.exec(
        select(Observation).where(Observation.series_id == series_id, Observation.month == month_date)
    ).first()

    if existing:
        if not overwrite:
            raise HTTPException(status_code=409, detail=f"month {payload.month} already exists")
        existing.value = float(payload.value)
        session.add(existing)
        appended = False
    else:
        session.add(Observation(series_id=series_id, month=month_date, value=float(payload.value)))
        appended = True

    session.commit()

    ma = _train_and_persist(session, series)

    total = session.exec(select(Observation).where(Observation.series_id == series_id)).all()

    return AppendOut(
        seriesId=series_id,
        appended=appended,
        totalCount=len(total),
        trainedAt=ma.trained_at.isoformat(),
    )


@router.get("/{series_id}/forecast", response_model=ForecastOut)
def get_forecast(
    series_id: str,
    horizon: int = Query(default=12, ge=1, le=60),
    session=Depends(get_session),
):
    series = session.get(Series, series_id)
    if not series:
        raise HTTPException(status_code=404, detail="series not found")

    obs = _load_observations(session, series_id)
    if len(obs) < 2:
        raise HTTPException(status_code=400, detail="Not enough observations")

    artifact = session.exec(select(ModelArtifact).where(ModelArtifact.series_id == series_id)).first()
    if not artifact:
        artifact = _train_and_persist(session, series)

    last_month = pd.Timestamp(obs[-1].month)

    # residual std from stored metrics_json if possible
    # (for now: reuse backtest residual via re-running simple backtest in service)
    # We'll just parse MAE/MAPE; bands use fallback if no residual.
    fc = do_forecast(
        series_id=series_id,
        last_month=last_month,
        horizon=horizon,
        artifact_path=artifact.artifact_path,
        residual_std=None,
    )

    hist_vals = [float(o.value) for o in obs]
    fc_vals = [p["yhat"] for p in fc]
    ins = heuristic_insights(hist_vals, fc_vals)

    # parse metrics json
    try:
        import json

        mj = json.loads(artifact.metrics_json)
        backtest = mj.get("backtest")
        bt = None
        if backtest:
            bt = BacktestMetrics(mae=backtest.get("mae"), mape=backtest.get("mape"))
        metrics = ForecastMetrics(modelType=artifact.model_type, backtest=bt)
    except Exception:
        metrics = ForecastMetrics(modelType=artifact.model_type, backtest=None)

    return ForecastOut(
        seriesId=series_id,
        horizon=horizon,
        history=[ObservationOut(month=format_month(o.month), value=float(o.value)) for o in obs],
        forecast=fc,
        metrics=metrics,
        insights=InsightsOut(summary=ins.summary, bullets=ins.bullets, method=ins.method),
    )
