"""EEG seizure-segment detection (STUB: returns fixed segments).

NON-NEGOTIABLE RULES FOR THIS TASK (and any real model that replaces the stub):
- Output always carries `model_version_id` and `generated_at`.
- Output is always `review_status = PENDING`. This worker NEVER writes to the
  patient record; a neurologist must accept or reject each finding first.
- The raw AI output is immutable. The clinician's decision is stored as a
  separate review record that references it; it never overwrites it.
- Idempotent on `idempotency_key`: the same key returns the first result.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from epicare_ai.contracts import SeizureDetectionInput, SeizureDetectionOutput, SeizureSegment
from epicare_ai.idempotency import JobResult, run_idempotent
from epicare_ai.registry import ModelRegistry, TaskType


async def detect_seizure_segments(
    ctx: dict[str, Any],
    *,
    idempotency_key: str,
    recording_id: UUID | str,
    storage_ref: str,
    model_version_id: str | None = None,
) -> JobResult:
    params = SeizureDetectionInput(
        recording_id=recording_id,
        storage_ref=storage_ref,
        model_version_id=model_version_id,
    )
    registry: ModelRegistry = ctx["registry"]
    version = registry.resolve(TaskType.EEG_SEIZURE_DETECTION, params.model_version_id)

    async def work() -> JobResult:
        # Real implementation: stream the EDF from object storage, run the model
        # in a process pool (CPU/GPU-bound), map windows back to milliseconds.
        output = SeizureDetectionOutput(
            model_version_id=version,
            generated_at=datetime.now(UTC),
            recording_id=params.recording_id,
            segments=[
                SeizureSegment(
                    start_ms=12_000,
                    end_ms=47_500,
                    channels=["F3-C3", "C3-P3"],
                    predicted_label="focal_seizure",
                    confidence=0.87,
                ),
                SeizureSegment(
                    start_ms=310_250,
                    end_ms=322_000,
                    channels=["Fp2-F8"],
                    predicted_label="artifact_suspected",
                    confidence=0.41,
                ),
            ],
        )
        return output.model_dump(mode="json")

    return await run_idempotent(
        ctx["redis"],
        task_name="detect_seizure_segments",
        idempotency_key=idempotency_key,
        work=work,
    )
