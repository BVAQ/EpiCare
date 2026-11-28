import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from redis.asyncio import Redis

from epicare_ai.core.config import get_settings
from epicare_ai.registry import ModelRegistry, UnknownModelVersionError
from epicare_ai.tasks.dre_risk import score_dre_risk
from epicare_ai.tasks.eeg_detection import detect_seizure_segments
from epicare_ai.tasks.previsit_summary import build_previsit_summary


@pytest.fixture
async def ctx() -> AsyncIterator[dict[str, Any]]:
    settings = get_settings()
    redis = Redis.from_url(settings.redis_url)
    yield {"redis": redis, "registry": ModelRegistry(settings)}
    await redis.aclose()


def _assert_reviewable(out: dict[str, Any]) -> None:
    assert out["review_status"] == "PENDING"
    assert out["model_version_id"]
    assert out["generated_at"]


async def test_detect_seizure_segments(ctx: dict[str, Any]) -> None:
    out = await detect_seizure_segments(
        ctx,
        idempotency_key=str(uuid.uuid4()),
        recording_id=str(uuid.uuid4()),
        storage_ref="eeg/2026/rec.edf",
    )
    _assert_reviewable(out)
    seg = out["segments"][0]
    assert {"start_ms", "end_ms", "channels", "predicted_label", "confidence"} <= seg.keys()


async def test_score_dre_risk(ctx: dict[str, Any]) -> None:
    out = await score_dre_risk(
        ctx,
        idempotency_key=str(uuid.uuid4()),
        patient_id=str(uuid.uuid4()),
        window_from="2026-01-01T00:00:00Z",
        window_to="2026-06-30T00:00:00Z",
    )
    _assert_reviewable(out)
    assert 0 <= out["risk_score"] <= 1
    assert out["contributing_factors"]


async def test_build_previsit_summary_is_idempotent(ctx: dict[str, Any]) -> None:
    key = str(uuid.uuid4())
    patient = str(uuid.uuid4())
    first = await build_previsit_summary(
        ctx, idempotency_key=key, patient_id=patient, since="2026-01-01T00:00:00Z"
    )
    second = await build_previsit_summary(
        ctx, idempotency_key=key, patient_id=patient, since="2026-01-01T00:00:00Z"
    )
    _assert_reviewable(first)
    # Same generated_at proves the second call returned the stored result.
    assert first == second


async def test_unknown_model_version_is_rejected(ctx: dict[str, Any]) -> None:
    with pytest.raises(UnknownModelVersionError):
        await detect_seizure_segments(
            ctx,
            idempotency_key=str(uuid.uuid4()),
            recording_id=str(uuid.uuid4()),
            storage_ref="x",
            model_version_id="does-not-exist",
        )
