from typing import Literal
from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


Metric = Literal[
    "revenue",
    "orders",
    "cancellation_rate",
    "delivery_time",
    "aov"
]


class StrictRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )


class ChatRequest(StrictRequest):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    session_id: UUID | None = None


class AlertRequest(StrictRequest):

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    days: int = Field(
        default=180,
        ge=30,
        le=365
    )

    max_alerts: int = Field(
        default=10,
        ge=1,
        le=20
    )


class ForecastRequest(StrictRequest):

    metric: Metric

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    horizon: int = Field(
        default=14,
        ge=1,
        le=30
    )

    days: int = Field(
        default=180,
        ge=60,
        le=365
    )


class AnomalyRequest(StrictRequest):

    metric: Metric

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    days: int = Field(
        default=180,
        ge=30,
        le=365
    )

    window: int = Field(
        default=28,
        ge=14,
        le=90
    )

    threshold: float = Field(
        default=3.5,
        ge=2,
        le=10,
        allow_inf_nan=False
    )


class InvestigationRequest(StrictRequest):

    metric: Metric

    event_date: date

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )


class IncomingBusinessRequest(StrictRequest):

    source: str = Field(
        min_length=1,
        max_length=100
    )

    data_kind: Literal["demo", "authorized"]

    city: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )