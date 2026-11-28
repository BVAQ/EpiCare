"""Input/output schemas for AI jobs. This is the contract between the API
(producer of jobs, consumer of results) and this worker.

Invariants encoded here:
- every output carries `model_version_id` and `generated_at`;
- every output starts as `review_status = PENDING`; only a clinician's
  separate review record can move a finding into the patient's chart;
- outputs are frozen: the raw AI result is never edited after creation.
"""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReviewStatus(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, protected_namespaces=())


class AiOutput(BaseModel):
    model_config = ConfigDict(frozen=True, protected_namespaces=())

    model_version_id: str
    generated_at: datetime
    # The worker can only ever emit PENDING; ACCEPTED/REJECTED live on the
    # clinician's review record, not on the AI output.
    review_status: Literal[ReviewStatus.PENDING] = ReviewStatus.PENDING


# ---------------------------------------------------------------- EEG detection
class SeizureDetectionInput(_Input):
    recording_id: UUID
    storage_ref: str = Field(description="Object key of the EDF file in the EEG bucket")
    model_version_id: str | None = None


class SeizureSegment(BaseModel):
    model_config = ConfigDict(frozen=True)

    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)
    channels: list[str]
    predicted_label: str
    confidence: float = Field(ge=0.0, le=1.0)


class SeizureDetectionOutput(AiOutput):
    recording_id: UUID
    segments: list[SeizureSegment]


# ---------------------------------------------------------------- DRE risk
class RiskLevel(StrEnum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"


class DreRiskInput(_Input):
    patient_id: UUID
    window_from: datetime
    window_to: datetime
    model_version_id: str | None = None


class ContributingFactor(BaseModel):
    model_config = ConfigDict(frozen=True)

    factor: str
    weight: float
    description: str


class DreRiskOutput(AiOutput):
    patient_id: UUID
    risk_score: float = Field(ge=0.0, le=1.0)
    risk_level: RiskLevel
    contributing_factors: list[ContributingFactor]


# ---------------------------------------------------------------- pre-visit summary
class PrevisitSummaryInput(_Input):
    patient_id: UUID
    since: datetime


class PrevisitSummaryOutput(AiOutput):
    patient_id: UUID
    summary_text: str
    highlights: list[str]
