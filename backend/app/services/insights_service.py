from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Insights:
    summary: str
    bullets: list[str]
    method: str


def heuristic_insights(history: list[float], forecast: list[float]) -> Insights:
    bullets: list[str] = []

    if not history:
        return Insights(
            summary="No historical data provided.",
            bullets=["Upload monthly history to generate insights."],
            method="heuristic",
        )

    n = len(history)
    first = sum(history[: min(3, n)]) / min(3, n)
    last = sum(history[max(0, n - 3) :]) / min(3, n)

    direction = "increasing" if last > first else "decreasing" if last < first else "flat"

    mean = sum(history) / n
    variance = sum((x - mean) ** 2 for x in history) / max(1, n - 1)
    std = math.sqrt(variance)
    cov = std / mean if mean != 0 else None

    bullets.append(f"Trend looks {direction} (last 3-month avg vs first 3-month avg).")

    if cov is not None:
        if cov < 0.1:
            bullets.append("Consumption appears relatively stable month-to-month.")
        elif cov < 0.25:
            bullets.append("Consumption shows moderate variability.")
        else:
            bullets.append("Consumption is volatile; forecasts may be less reliable.")

    if forecast:
        bullets.append(
            f"Next month forecast is {forecast[0]:.1f} vs last actual {history[-1]:.1f}."
        )

    summary = (
        f"Over the last {n} months, consumption is {direction}. "
        "Forecast projects the next year based on this pattern."
    )

    return Insights(summary=summary, bullets=bullets[:5], method="heuristic")
