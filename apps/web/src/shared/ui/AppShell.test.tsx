import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { AuthProvider } from '@/shared/auth/AuthContext';
import type { AuthUser } from '@/shared/auth/AuthContext';

import { AppShell } from './AppShell';

const neurologist: AuthUser = {
  id: 'u-1',
  displayName: 'BS. Trần Thị B',
  role: 'NEUROLOGIST',
  departmentId: null,
};

function renderShell(user: AuthUser) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <AuthProvider initialState={{ user, token: 'tkn' }}>
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route path="/" element={<AppShell />}>
              <Route index element={<p>page content</p>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe('AppShell', () => {
  const fetchMock = vi.fn();

  beforeEach(() => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ version: '9.9.9', env: 'test', commit_sha: 'x', roles: [] }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    fetchMock.mockReset();
  });

  it('renders sidebar, user info and the routed page', async () => {
    renderShell(neurologist);

    expect(screen.getByRole('navigation', { name: 'Điều hướng chính' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Trang chủ/ })).toHaveAttribute('href', '/');
    expect(screen.getByText('BS. Trần Thị B')).toBeInTheDocument();
    expect(screen.getByText('Bác sĩ thần kinh nhi')).toBeInTheDocument();
    expect(screen.getByText('page content')).toBeInTheDocument();
    expect(await screen.findByText(/API v9\.9\.9/)).toBeInTheDocument();
  });

  it('sends bearer token and a request id to the API', async () => {
    renderShell(neurologist);
    await screen.findByText(/API v9\.9\.9/);

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = new Headers(init.headers);
    expect(url).toBe('http://api.test/api/v1/meta');
    expect(headers.get('Authorization')).toBe('Bearer tkn');
    expect(headers.get('X-Request-ID')).toMatch(/^[0-9a-f-]{36}$/);
  });

  it('hides menu entries the role may not see', () => {
    renderShell({ ...neurologist, role: 'PARENT_GUARDIAN' });
    expect(screen.queryByRole('link', { name: /Trang chủ/ })).not.toBeInTheDocument();
  });
});
