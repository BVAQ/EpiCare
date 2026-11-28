import { useAuth } from '@/shared/auth/AuthContext';
import { ROLE_LABELS } from '@/types/role';

export function HomePage() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <section className="space-y-2">
      <h1 className="text-2xl font-semibold">Xin chào, {user.displayName}</h1>
      <p className="text-muted-foreground">
        Vai trò: <span data-testid="current-role">{ROLE_LABELS[user.role]}</span> ({user.role})
      </p>
    </section>
  );
}
