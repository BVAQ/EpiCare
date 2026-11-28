"""PACS integration boundary.

EEG recordings arrive from the hospital PACS, never from user uploads. The real
client (DICOMweb/QIDO-RS or vendor API, TBD) will be polled by a scheduled job
that streams each new study into the EEG bucket.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from epicare_api.core.config import Settings


@dataclass(frozen=True, slots=True)
class StudyRef:
    study_uid: str
    patient_external_id: str  # hospital MRN; mapped to our patient id at ingest time
    modality: str
    started_at: datetime
    size_bytes: int


@runtime_checkable
class PacsClient(Protocol):
    async def list_new_studies(self, since: datetime) -> list[StudyRef]: ...

    async def fetch_study(self, uid: str) -> bytes:
        """Returns the raw EDF payload.

        The real implementation should stream to object storage instead of
        returning bytes (files are hundreds of MB); this signature is kept
        simple until the PACS vendor API is known.
        """
        ...


class FakePacsClient:
    """Deterministic data so local dev and tests never depend on hospital systems."""

    _STUDIES = (
        StudyRef(
            study_uid="1.2.826.0.1.3680043.8.498.1",
            patient_external_id="MRN-0001",
            modality="EEG",
            started_at=datetime(2026, 1, 15, 8, 30, tzinfo=UTC),
            size_bytes=256,
        ),
        StudyRef(
            study_uid="1.2.826.0.1.3680043.8.498.2",
            patient_external_id="MRN-0002",
            modality="EEG",
            started_at=datetime(2026, 1, 16, 14, 0, tzinfo=UTC),
            size_bytes=256,
        ),
    )

    async def list_new_studies(self, since: datetime) -> list[StudyRef]:
        return [s for s in self._STUDIES if s.started_at > since]

    async def fetch_study(self, uid: str) -> bytes:
        if not any(s.study_uid == uid for s in self._STUDIES):
            raise KeyError(uid)
        # 256-byte EDF header placeholder: "0" version field padded with spaces.
        return b"0".ljust(256, b" ")


def build_pacs_client(settings: Settings) -> PacsClient:
    match settings.pacs_backend:
        case "fake":
            return FakePacsClient()
