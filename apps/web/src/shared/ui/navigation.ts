import { Home } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';

import { HOSPITAL_ROLES } from '@/types/role';
import type { Role } from '@/types/role';

export interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
  /** Who sees the menu entry. The route itself should use <RequireRole> with the same list. */
  roles: readonly Role[];
}

/**
 * Single registry of portal modules. Each business module (patients, seizures,
 * EEG review, prescriptions...) adds one entry here and one route in
 * app/router.tsx.
 */
export const NAV_ITEMS: readonly NavItem[] = [
  { path: '/', label: 'Trang chủ', icon: Home, roles: HOSPITAL_ROLES },
];

export function navItemsFor(role: Role): NavItem[] {
  return NAV_ITEMS.filter((item) => item.roles.includes(role));
}
