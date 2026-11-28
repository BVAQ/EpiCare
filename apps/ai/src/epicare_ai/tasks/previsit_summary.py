"""Pre-visit summary for the neurologist (STUB: returns fixed text).

NON-NEGOTIABLE RULES FOR THIS TASK (and any real model that replaces the stub):
- Output always carries `model_version_id` and `generated_at`.
- Output is always `review_status = PENDING`. This worker NEVER writes to the
  patient record; the doctor reads, then accepts or rejects the summary.
- The raw AI output is immutable. The clinician's decision (and any edited
  wording) is stored as a separate record; the original text is kept as-is.
- Idempotent on `idempotency_key`: the same key returns the first result.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from epicare_ai.contracts import PrevisitSummaryInput, PrevisitSummaryOutput
from epicare_ai.idempotency import JobResult, run_idempotent
from epicare_ai.registry import ModelRegistry, TaskType


async def build_previsit_summary(
    ctx: dict[str, Any],
    *,
    idempotency_key: str,
    patient_id: UUID | str,
    since: datetime | str,
) -> JobResult:
    params = PrevisitSummaryInput(
        patient_id=patient_id,
        since=since,
    )
    registry: ModelRegistry = ctx["registry"]
    version = registry.active_version(TaskType.PREVISIT_SUMMARY)

    async def work() -> JobResult:
        output = PrevisitSummaryOutput(
            model_version_id=version,
            generated_at=datetime.now(UTC),
            patient_id=params.patient_id,
            summary_text=(
                "Since the last visit the caregiver logged 4 seizures (2 focal, 2 unclassified). "
                "Medication adherence reported at 92%. One EEG recording awaits review."
            ),
            highlights=[
                "Seizure count unchanged vs. previous period",
                "Two missed evening doses reported",
                "Pending EEG review",
            ],
        )
        return output.model_dump(mode="json")

    return await run_idempotent(
        ctx["redis"], task_name="build_previsit_summary", idempotency_key=idempotency_key, work=work
    )
