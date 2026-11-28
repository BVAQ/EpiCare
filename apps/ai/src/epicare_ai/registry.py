"""Which model version is active for each AI task type.

Every AI output is stamped with the model_version_id that produced it, so a
clinician (or an auditor) can always tell which model said what. Today the
mapping comes from env vars; later `ModelRegistry` will read the
AI_MODEL_VERSION table (status = ACTIVE) and cache it briefly. Callers only
use `active_version()` / `resolve()`, so that switch won't touch them.
"""

from enum import StrEnum

from epicare_ai.core.config import AiSettings


class TaskType(StrEnum):
    EEG_SEIZURE_DETECTION = "EEG_SEIZURE_DETECTION"
    DRE_RISK = "DRE_RISK"
    PREVISIT_SUMMARY = "PREVISIT_SUMMARY"


class UnknownModelVersionError(ValueError):
    pass


class ModelRegistry:
    def __init__(self, settings: AiSettings) -> None:
        self._active: dict[TaskType, str] = {
            TaskType.EEG_SEIZURE_DETECTION: settings.ai_model_eeg_detection,
            TaskType.DRE_RISK: settings.ai_model_dre_risk,
            TaskType.PREVISIT_SUMMARY: settings.ai_model_previsit_summary,
        }

    def active_version(self, task: TaskType) -> str:
        return self._active[task]

    def resolve(self, task: TaskType, requested: str | None) -> str:
        """Use the caller's pinned version if given (e.g. reproducing an old
        result), otherwise the active one. Unknown versions are rejected so a
        typo can't silently run a different model than intended."""
        if requested is None:
            return self.active_version(task)
        if requested != self._active[task]:
            # Only one version per task is loadable until the DB-backed registry exists.
            raise UnknownModelVersionError(f"{task}: model version {requested!r} is not available")
        return requested
