import type { ApiRole } from '@/shared/api/types';

/** Must match `epicare_api.core.roles.Role`; the type check below enforces it. */
export const ROLES = [
  'PARENT_GUARDIAN',
  'NEUROLOGIST',
  'NURSE',
  'EEG_TECHNICIAN',
  'DEPARTMENT_MANAGER',
  'SYSTEM_ADMIN',
  'BACKUP_ADMIN',
] as const;

export type Role = (typeof ROLES)[number];

// Fails `tsc` if the backend enum (via generated OpenAPI types) and this list drift apart.
type Exact<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
const _rolesMatchBackend: Exact<Role, ApiRole> = true;
void _rolesMatchBackend;

export const ROLE_LABELS: Record<Role, string> = {
  PARENT_GUARDIAN: 'Phụ huynh / Người giám hộ',
  NEUROLOGIST: 'Bác sĩ thần kinh nhi',
  NURSE: 'Điều dưỡng',
  EEG_TECHNICIAN: 'Kỹ thuật viên EEG',
  DEPARTMENT_MANAGER: 'Trưởng khoa',
  SYSTEM_ADMIN: 'Quản trị hệ thống',
  BACKUP_ADMIN: 'Quản trị sao lưu',
};

/** Roles that may use the hospital portal; parents use the (future) mobile app. */
export const HOSPITAL_ROLES: readonly Role[] = ROLES.filter((r) => r !== 'PARENT_GUARDIAN');

export function isRole(value: unknown): value is Role {
  return typeof value === 'string' && (ROLES as readonly string[]).includes(value);
}
