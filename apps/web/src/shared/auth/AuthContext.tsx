import { createContext, useCallback, useContext, useMemo, useState } from 'react';
import type { ReactNode } from 'react';

import { setAuthToken } from '@/shared/api/client';
import { isRole } from '@/types/role';
import type { Role } from '@/types/role';

export interface AuthUser {
  id: string;
  displayName: string;
  role: Role;
  departmentId: string | null;
}

interface AuthState {
  user: AuthUser | null;
  /** null until real login exists; the dev API then falls back to its mock user. */
  token: string | null;
}

interface AuthContextValue extends AuthState {
  isAuthenticated: boolean;
  signIn: (user: AuthUser, token?: string | null) => void;
  signOut: () => void;
}

// sessionStorage (not localStorage): a shared ward computer forgets the
// session when the browser closes.
const STORAGE_KEY = 'epicare.auth';

function readStored(): AuthState {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return { user: null, token: null };
    const parsed = JSON.parse(raw) as Partial<AuthState>;
    if (parsed.user && isRole(parsed.user.role)) {
      return { user: parsed.user, token: parsed.token ?? null };
    }
  } catch {
    // Corrupt storage: treat as signed out.
  }
  return { user: null, token: null };
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({
  children,
  initialState,
}: {
  children: ReactNode;
  /** For tests and stories. */
  initialState?: AuthState;
}) {
  const [state, setState] = useState<AuthState>(() => {
    const initial = initialState ?? readStored();
    setAuthToken(initial.token);
    return initial;
  });

  const signIn = useCallback((user: AuthUser, token: string | null = null) => {
    const next = { user, token };
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    setAuthToken(token);
    setState(next);
  }, []);

  const signOut = useCallback(() => {
    sessionStorage.removeItem(STORAGE_KEY);
    setAuthToken(null);
    setState({ user: null, token: null });
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ ...state, isAuthenticated: state.user !== null, signIn, signOut }),
    [state, signIn, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components -- hook belongs with its provider
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
