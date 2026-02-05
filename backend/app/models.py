from __future__ import annotations

import datetime as dt
import uuid

from sqlmodel import SQLModel, Field, Relationship, Column, UniqueConstraint
from sqlalchemy import Date


class Series(SQLModel, table=True):
    __tablename__ = "series"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(default="Raw Material")
    unit: str = Field(default="units")
    created_at: dt.datetime = Field(default_factory=lambda: dt.datetime.utcnow())

    observations: list["Observation"] = Relationship(back_populates="series")
    artifact: "ModelArtifact | None" = Relationship(back_populates="series")


class Observation(SQLModel, table=True):
    __tablename__ = "observations"
    __table_args__ = (UniqueConstraint("series_id", "month", name="uq_series_month"),)

    id: int | None = Field(default=None, primary_key=True)
    series_id: str = Field(foreign_key="series.id", index=True)

    # store as first day of month
    month: dt.date = Field(sa_column=Column(Date, nullable=False), index=True)
    value: float

    created_at: dt.datetime = Field(default_factory=lambda: dt.datetime.utcnow())

    series: Series = Relationship(back_populates="observations")


class ModelArtifact(SQLModel, table=True):
    __tablename__ = "model_artifacts"

    id: int | None = Field(default=None, primary_key=True)
    series_id: str = Field(foreign_key="series.id", unique=True, index=True)

    model_type: str
    artifact_path: str
    trained_at: dt.datetime = Field(default_factory=lambda: dt.datetime.utcnow())
    train_rows: int
    metrics_json: str

    series: Series = Relationship(back_populates="artifact")
