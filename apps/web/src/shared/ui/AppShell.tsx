import { useQuery } from '@tanstack/react-query';
import { LogOut } from 'lucide-react';
import { Outlet, useNavigate } from 'react-router-dom';

import { apiFetch } from '@/shared/api/client';
import type { MetaResponse } from '@/shared/api/types';
import { useAuth } from '@/shared/auth/AuthContext';
import { ROLE_LABELS } from '@/types/role';

import { ErrorBoundary } from './ErrorBoundary';
import { Button } from './primitives/button';
import { Sidebar } from './Sidebar';

function ApiStatus() {
  const meta = useQuery({
    queryKey: ['meta'],
    queryFn: () => apiFetch<MetaResponse>('/api/v1/meta'),
    staleTime: 5 * 60_000,
  });
  if (meta.isPending) return <span>API: …</span>;
  if (meta.isError) return <span className="text-destructive">API: mất kết nối</span>;
  return (
    <span>
      API v{meta.data.version} · {meta.data.env}
    </span>
  );
}

export function AppShell() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b px-6">
          <div className="text-xs text-muted-foreground">
            <ApiStatus />
          </div>
          {user && (
            <div className="flex items-center gap-4">
              <div className="text-right text-sm leading-tight">
                <div className="font-medium">{user.displayName}</div>
                <div className="text-xs text-muted-foreground">{ROLE_LABELS[user.role]}</div>
              </div>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Đăng xuất"
                onClick={() => {
                  signOut();
                  navigate('/login', { replace: true });
                }}
              >
                <LogOut className="h-4 w-4" />
              </Button>
            </div>
          )}
        </header>
        <main className="flex-1 p-6">
          {/* Per-page boundary: one broken module must not blank the whole portal. */}
          <ErrorBoundary>
            <Outlet />
          </ErrorBoundary>
        </main>
      </div>
    </div>
  );
}
