import { NavLink } from 'react-router-dom';

import { useAuth } from '@/shared/auth/AuthContext';
import { cn } from '@/shared/lib/utils';

import { navItemsFor } from './navigation';

export function Sidebar() {
  const { user } = useAuth();
  if (!user) return null;
  const items = navItemsFor(user.role);

  return (
    <aside className="flex w-60 shrink-0 flex-col border-r bg-secondary/40">
      <div className="flex h-14 items-center border-b px-5 text-lg font-semibold text-primary">
        EpiCare
      </div>
      <nav aria-label="Điều hướng chính" className="flex flex-1 flex-col gap-1 p-3">
        {items.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-accent text-accent-foreground'
                  : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
              )
            }
          >
            <Icon className="h-4 w-4" aria-hidden />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
