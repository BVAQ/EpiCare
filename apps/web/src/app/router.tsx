import { createBrowserRouter } from 'react-router-dom';
import type { RouteObject } from 'react-router-dom';

import { ForbiddenPage } from '@/pages/ForbiddenPage';
import { HomePage } from '@/pages/HomePage';
import { LoginPage } from '@/pages/LoginPage';
import { NotFoundPage } from '@/pages/NotFoundPage';
import { RequireAuth } from '@/shared/auth/RequireAuth';
import { RequireRole } from '@/shared/auth/RequireRole';
import { AppShell } from '@/shared/ui/AppShell';
import { HOSPITAL_ROLES } from '@/types/role';

export const routes: RouteObject[] = [
  { path: '/login', element: <LoginPage /> },
  { path: '/403', element: <ForbiddenPage /> },
  {
    path: '/',
    element: (
      <RequireAuth>
        <AppShell />
      </RequireAuth>
    ),
    children: [
      {
        index: true,
        element: (
          <RequireRole roles={HOSPITAL_ROLES}>
            <HomePage />
          </RequireRole>
        ),
      },
      // Business modules mount here, each wrapped in <RequireRole>.
    ],
  },
  { path: '*', element: <NotFoundPage /> },
];

export function createAppRouter() {
  // Opt into v7 behaviour now so the eventual upgrade is a no-op.
  return createBrowserRouter(routes, {
    future: {
      v7_relativeSplatPath: true,
      v7_fetcherPersist: true,
      v7_normalizeFormMethod: true,
      v7_partialHydration: true,
      v7_skipActionErrorRevalidation: true,
    },
  });
}
