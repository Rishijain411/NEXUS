"""NEXUS Prediction Domain Models.

Models for ML-generated risk predictions and their explanations.
All predictions must include uncertainty quantification.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from nexus.domain.enums import RiskClass


def _classify_risk(probability: float) -> RiskClass:
    """Classify a probability into a RiskClass.

    Thresholds are modeling assumptions documented in MODEL_CARD.md.
    Not verified against CEA operational thresholds.
    """
    if probability >= 0.80:
        return RiskClass.CRITICAL
    elif probability >= 0.60:
        return RiskClass.HIGH
    elif probability >= 0.30:
        return RiskClass.MEDIUM
    else:
        return RiskClass.LOW


class FactorContribution(BaseModel):
    """A single feature's contribution to a prediction.

    Used to explain why a prediction was made.
    """

    model_config = ConfigDict(frozen=True)

    feature_name: str = Field(description="Name of the feature (from FeatureMetadata)")
    feature_value: float | None = Field(
        default=None,
        description="The actual feature value at prediction time",
    )
    importance: float = Field(
        ge=0.0,
        description="Feature importance score (e.g., SHAP value magnitude)",
    )
    direction: str = Field(
        description="Effect direction: 'increases_risk' or 'decreases_risk'",
        pattern=r"^(increases_risk|decreases_risk)$",
    )
    units: str | None = Field(default=None, description="Units of the feature value")


class Prediction(BaseModel):
    """A risk prediction for a single power plant at a specific timestamp.

    INV-001: prediction_timestamp is the as_of point — no future data may have
    contributed to the features used to generate this prediction.

    The prediction answers: "What is the probability that this plant
    enters critical fuel status within horizon_days?"
    """

    model_config = ConfigDict(
        populate_by_name=True,
        protected_namespaces=(),  # Allow model_version field without conflict
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    plant_id: uuid.UUID = Field(description="ID of the power plant being scored")
    prediction_timestamp: datetime = Field(
        description="UTC timestamp of when this prediction was generated. "
        "INV-001: all features used must have observed_at <= prediction_timestamp.",
    )
    horizon_days: int = Field(
        default=7,
        ge=1,
        le=30,
        description="Prediction horizon in days. Default 7. "
        "MODELING ASSUMPTION: 7 days chosen as operationally relevant window.",
    )
    risk_probability: float = Field(
        ge=0.0,
        le=1.0,
        description="Probability that the plant enters CRITICAL fuel status "
        "within horizon_days. Calibrated probability from the ML model.",
    )
    risk_class: RiskClass = Field(
        description="Risk classification derived from risk_probability. "
        "Thresholds: CRITICAL>=0.80, HIGH>=0.60, MEDIUM>=0.30, LOW<0.30.",
    )
    prediction_interval_lower: float = Field(
        ge=0.0,
        le=1.0,
        description="Lower bound of 95% prediction interval",
    )
    prediction_interval_upper: float = Field(
        ge=0.0,
        le=1.0,
        description="Upper bound of 95% prediction interval",
    )
    model_version: str = Field(
        description="Identifier of the model version that generated this prediction "
        "(MLflow run ID or registered model version)",
    )
    feature_version: str = Field(
        description="Hash or version identifier of the feature set used",
    )
    data_quality_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Data quality score for the features used in this prediction. "
        "1.0 = all features present and fresh. <1.0 = missing or stale features.",
    )
    data_freshness_hours: float | None = Field(
        default=None,
        ge=0.0,
        description="Hours since the most recent source observation. "
        "Displayed to users so they know how current the prediction is.",
    )
    top_factors: list[FactorContribution] = Field(
        default_factory=list,
        description="Top contributing features (ordered by importance, descending). "
        "Should contain 3–10 factors for interpretability.",
    )

    @field_validator("prediction_timestamp")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError(
                "prediction_timestamp must be UTC-aware. INV-004 violation."
            )
        return v

    @model_validator(mode="after")
    def validate_interval(self) -> "Prediction":
        """Prediction interval must bracket the point estimate."""
        if self.prediction_interval_lower > self.risk_probability:
            raise ValueError(
                f"prediction_interval_lower ({self.prediction_interval_lower}) "
                f"must be <= risk_probability ({self.risk_probability})"
            )
        if self.prediction_interval_upper < self.risk_probability:
            raise ValueError(
                f"prediction_interval_upper ({self.prediction_interval_upper}) "
                f"must be >= risk_probability ({self.risk_probability})"
            )
        return self

    @model_validator(mode="after")
    def validate_risk_class_consistency(self) -> "Prediction":
        """risk_class must match risk_probability per the thresholds."""
        expected = _classify_risk(self.risk_probability)
        if self.risk_class != expected:
            raise ValueError(
                f"risk_class '{self.risk_class}' is inconsistent with "
                f"risk_probability {self.risk_probability:.3f}. "
                f"Expected '{expected}' based on classification thresholds."
            )
        return self

    @classmethod
    def from_probability(
        cls,
        plant_id: uuid.UUID,
        prediction_timestamp: datetime,
        risk_probability: float,
        model_version: str,
        feature_version: str,
        data_quality_score: float,
        *,
        prediction_interval_lower: float | None = None,
        prediction_interval_upper: float | None = None,
        horizon_days: int = 7,
        top_factors: list[FactorContribution] | None = None,
        data_freshness_hours: float | None = None,
    ) -> "Prediction":
        """Convenience constructor that auto-classifies risk."""
        margin = min(risk_probability * 0.15, 0.10)
        lower = prediction_interval_lower if prediction_interval_lower is not None else max(0.0, risk_probability - margin)
        upper = prediction_interval_upper if prediction_interval_upper is not None else min(1.0, risk_probability + margin)
        return cls(
            plant_id=plant_id,
            prediction_timestamp=prediction_timestamp,
            horizon_days=horizon_days,
            risk_probability=risk_probability,
            risk_class=_classify_risk(risk_probability),
            prediction_interval_lower=lower,
            prediction_interval_upper=upper,
            model_version=model_version,
            feature_version=feature_version,
            data_quality_score=data_quality_score,
            data_freshness_hours=data_freshness_hours,
            top_factors=top_factors or [],
        )
