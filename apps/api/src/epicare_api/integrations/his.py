"""HIS integration boundary.

The drug formulary is owned by the hospital HIS; EpiCare keeps a read-only
synced copy so prescriptions always reference codes the hospital recognises.
"""

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from epicare_api.core.config import Settings


@dataclass(frozen=True, slots=True)
class DrugRecord:
    his_code: str
    generic_name: str
    brand_name: str | None
    form: str
    strength: str
    is_antiseizure: bool
    active: bool


@runtime_checkable
class HisClient(Protocol):
    async def sync_formulary(self) -> list[DrugRecord]: ...


class FakeHisClient:
    _FORMULARY = (
        DrugRecord("HIS-LEV-500", "levetiracetam", "Keppra", "tablet", "500 mg", True, True),
        DrugRecord(
            "HIS-VPA-200", "sodium valproate", "Depakine", "syrup", "200 mg/5 mL", True, True
        ),
        DrugRecord("HIS-CBZ-200", "carbamazepine", "Tegretol", "tablet", "200 mg", True, True),
        DrugRecord("HIS-PCM-250", "paracetamol", None, "syrup", "250 mg/5 mL", False, True),
    )

    async def sync_formulary(self) -> list[DrugRecord]:
        return list(self._FORMULARY)


def build_his_client(settings: Settings) -> HisClient:
    match settings.his_backend:
        case "fake":
            return FakeHisClient()
