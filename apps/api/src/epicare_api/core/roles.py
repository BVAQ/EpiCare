from enum import Enum


# Spec mandates `str, Enum`; StrEnum would differ only in str() output.
class Role(str, Enum):  # noqa: UP042
    """Keep in sync with apps/web/src/types/role.ts (the OpenAPI schema exposes it too)."""

    PARENT_GUARDIAN = "PARENT_GUARDIAN"
    NEUROLOGIST = "NEUROLOGIST"
    NURSE = "NURSE"
    EEG_TECHNICIAN = "EEG_TECHNICIAN"
    DEPARTMENT_MANAGER = "DEPARTMENT_MANAGER"
    SYSTEM_ADMIN = "SYSTEM_ADMIN"
    BACKUP_ADMIN = "BACKUP_ADMIN"
