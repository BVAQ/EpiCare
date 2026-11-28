import { QueryClientProvider } from '@tanstack/react-query';
import { useState } from 'react';
import { RouterProvider } from 'react-router-dom';

import { AuthProvider } from '@/shared/auth/AuthContext';
import { ErrorBoundary } from '@/shared/ui/ErrorBoundary';

import { queryClient } from './queryClient';
import { createAppRouter } from './router';

export function AppProviders() {
  // Created once per mount so tests/HMR don't share a stale router instance.
  const [router] = useState(createAppRouter);
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <RouterProvider router={router} future={{ v7_startTransition: true }} />
        </AuthProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
