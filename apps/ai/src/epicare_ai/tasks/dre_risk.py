"""Drug-resistant epilepsy (DRE) risk scoring (STUB: returns a fixed score).

NON-NEGOTIABLE RULES FOR THIS TASK (and any real model that replaces the stub):
- Output always carries `model_version_id` and `generated_at`.
- Output is always `review_status = PENDING`. This worker NEVER writes to the
  patient record; the risk index is advisory until a neurologist reviews it.
- The raw AI output is immutable. The clinician's decision is stored as a
  separate review record that references it; it never overwrites it.
- Idempotent on `idempotency_key`: the same key returns the first result.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from epicare_ai.contracts import ContributingFactor, DreRiskInput, DreRiskOutput, RiskLevel
from epicare_ai.idempotency import JobResult, run_idempotent
from epicare_ai.registry import ModelRegistry, TaskType


async def score_dre_risk(
    ctx: dict[str, Any],
    *,
    idempotency_key: str,
    patient_id: UUID | str,
    window_from: datetime | str,
    window_to: datetime | str,
    model_version_id: str | None = None,
) -> JobResult:
    params = DreRiskInput(
        patient_id=patient_id,
        window_from=window_from,
        window_to=window_to,
        model_version_id=model_version_id,
    )
    registry: ModelRegistry = ctx["registry"]
    version = registry.resolve(TaskType.DRE_RISK, params.model_version_id)

    async def work() -> JobResult:
        output = DreRiskOutput(
            model_version_id=version,
            generated_at=datetime.now(UTC),
            patient_id=params.patient_id,
            risk_score=0.62,
            risk_level=RiskLevel.MODERATE,
            contributing_factors=[
                ContributingFactor(
                    factor="failed_asm_count",
                    weight=0.35,
                    description="Two anti-seizure medications failed at adequate dose",
                ),
                ContributingFactor(
                    factor="seizure_frequency_trend",
                    weight=0.27,
                    description="Monthly seizure count not decreasing over the window",
                ),
            ],
        )
        return output.model_dump(mode="json")

    return await run_idempotent(
        ctx["redis"], task_name="score_dre_risk", idempotency_key=idempotency_key, work=work
    )
