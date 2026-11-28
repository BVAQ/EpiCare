import type { ReactNode } from 'react';
import { Navigate } from 'react-router-dom';

import type { Role } from '@/types/role';

import { useAuth } from './AuthContext';

/**
 * UI-level gate only: it hides screens a role can't use. The API enforces
 * the real permission check on every request.
 */
export function RequireRole({ roles, children }: { roles: readonly Role[]; children: ReactNode }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (!roles.includes(user.role)) return <Navigate to="/403" replace />;
  return <>{children}</>;
}
