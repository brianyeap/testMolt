from __future__ import annotations

import json
import math
import os
import pickle
from dataclasses import dataclass

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import Holt

from ..utils.dates import add_months


@dataclass
class BacktestResult:
    mae: float | None
    mape: float | None
    residual_std: float | None


@dataclass
class TrainResult:
    model_type: str
    artifact_path: str
    trained_rows: int
    backtest: BacktestResult | None


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    denom = np.where(y_true == 0, np.nan, y_true)
    ape = np.abs((y_true - y_pred) / denom)
    m = np.nanmean(ape)
    if np.isnan(m):
        return None
    return float(m)


def backtest(values: list[float]) -> BacktestResult | None:
    n = len(values)
    if n < 12:
        return None

    # train on first n-3, validate on last 3
    split = n - 3
    train = np.array(values[:split], dtype=float)
    test = np.array(values[split:], dtype=float)

    try:
        fit = Holt(train, exponential=False, damped_trend=False).fit(optimized=True)
        pred = fit.forecast(3)
        mae = float(np.mean(np.abs(test - pred)))
        mape = _safe_mape(test, pred)
        resid = test - pred
        residual_std = float(np.std(resid, ddof=1)) if len(resid) > 1 else float(np.std(resid))
        return BacktestResult(mae=mae, mape=mape, residual_std=residual_std)
    except Exception:
        # fallback: naive last value
        pred = np.repeat(train[-1], 3)
        mae = float(np.mean(np.abs(test - pred)))
        mape = _safe_mape(test, pred)
        resid = test - pred
        residual_std = float(np.std(resid, ddof=1)) if len(resid) > 1 else float(np.std(resid))
        return BacktestResult(mae=mae, mape=mape, residual_std=residual_std)


def train_model(series_id: str, months: list[pd.Timestamp], values: list[float], artifact_dir: str) -> TrainResult:
    os.makedirs(artifact_dir, exist_ok=True)
    y = np.array(values, dtype=float)

    bt = backtest(values)

    model_type = "holt_linear_trend"
    artifact_path = os.path.join(artifact_dir, f"{series_id}.pkl")

    try:
        fit = Holt(y, exponential=False, damped_trend=False).fit(optimized=True)
        payload = {"model_type": model_type, "fit": fit}
        with open(artifact_path, "wb") as f:
            pickle.dump(payload, f)
        return TrainResult(model_type=model_type, artifact_path=artifact_path, trained_rows=len(values), backtest=bt)
    except Exception:
        # fallback: moving average window 3
        model_type = "moving_average_3"
        window = 3
        ma = float(np.mean(y[-window:])) if len(y) >= window else float(np.mean(y))
        payload = {"model_type": model_type, "value": ma}
        with open(artifact_path, "wb") as f:
            pickle.dump(payload, f)
        return TrainResult(model_type=model_type, artifact_path=artifact_path, trained_rows=len(values), backtest=bt)


def forecast(series_id: str, last_month: pd.Timestamp, horizon: int, artifact_path: str, residual_std: float | None) -> list[dict]:
    with open(artifact_path, "rb") as f:
        payload = pickle.load(f)

    model_type = payload.get("model_type")

    if model_type == "holt_linear_trend":
        fit = payload["fit"]
        yhat = np.array(fit.forecast(horizon), dtype=float)
    else:
        base = float(payload.get("value", 0.0))
        yhat = np.repeat(base, horizon).astype(float)

    # uncertainty bands (naive): +/- 1.96 * residual_std (or 10% of yhat)
    if residual_std is None or math.isnan(residual_std):
        band = np.maximum(0.1 * np.abs(yhat), 1.0)
    else:
        band = np.repeat(1.96 * residual_std, horizon)

    out: list[dict] = []
    for i in range(horizon):
        month_dt = add_months(last_month.date(), i + 1)
        out.append(
            {
                "month": f"{month_dt.year:04d}-{month_dt.month:02d}",
                "yhat": float(yhat[i]),
                "yhat_lower": float(yhat[i] - band[i]),
                "yhat_upper": float(yhat[i] + band[i]),
            }
        )
    return out


def metrics_json(model_type: str, bt: BacktestResult | None) -> str:
    m = {"modelType": model_type, "backtest": None}
    if bt is not None:
        m["backtest"] = {"mae": bt.mae, "mape": bt.mape}
    return json.dumps(m)
