import { Link, NavLink } from 'react-router-dom';
import {
  Activity,
  ClipboardCheck,
  ClipboardList,
  FileSearch,
  FileText,
  Gavel,
  LayoutDashboard,
  ListChecks,
  ScrollText,
  Settings,
  ShieldCheck,
  UserRound,
  X,
} from 'lucide-react';
import { Avatar } from '@/components/ui/avatar';
import { useAuth } from '@/lib/auth';
import { cn } from '@/lib/utils';

export const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/regulations', label: 'Regulations', icon: Gavel },
  { to: '/obligations', label: 'Obligations', icon: ListChecks },
  { to: '/policies', label: 'Policies', icon: FileText },
  { to: '/controls', label: 'Controls', icon: ShieldCheck },
  { to: '/findings', label: 'Findings', icon: FileSearch },
  { to: '/action-plans', label: 'Action Plans', icon: ClipboardList },
  { to: '/review', label: 'Review Queue', icon: ClipboardCheck },
  { to: '/audit', label: 'Audit Logs', icon: Activity },
  { to: '/settings', label: 'Settings', icon: Settings },
  { to: '/profile', label: 'Profile', icon: UserRound },
] as const;

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user } = useAuth();
  return (
    <>
      {open && (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-slate-950/40 lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform dark:border-slate-800 dark:bg-slate-900 lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-100 px-5 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-brand-600 p-1.5 text-white">
              <ScrollText className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-bold leading-tight text-slate-900 dark:text-white">ReguLens AI</p>
              <p className="text-[10px] uppercase tracking-wider text-slate-500">Compliance Console</p>
            </div>
          </div>
          <button
            type="button"
            aria-label="Close sidebar"
            className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
            onClick={onClose}
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-4" aria-label="Main navigation">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100',
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-slate-100 px-4 py-3 dark:border-slate-800">
          <Link
            to="/profile"
            aria-label="Open profile settings"
            className="mb-2 flex items-center gap-2 rounded-md px-1 py-1 transition-colors hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <Avatar name={user?.name ?? 'User'} src={user?.avatar_url} size="sm" data-testid="sidebar-avatar" />
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-slate-800 dark:text-slate-100" data-testid="sidebar-user-name">
                {user?.name ?? 'User'}
              </p>
              <p className="truncate text-[10px] text-slate-500">{user?.role?.replace('_', ' ') ?? '—'}</p>
            </div>
          </Link>
          <p className="text-[11px] leading-4 text-slate-400">Synthetic data · Not for production decisions</p>
        </div>
      </aside>
    </>
  );
}
