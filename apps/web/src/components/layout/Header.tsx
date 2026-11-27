import { Menu, Moon, Sun, LogOut, Monitor, Radio } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/lib/auth';
import { useTheme, type Theme } from '@/lib/theme';
import { useRealtime } from '@/lib/realtime';
import { Avatar } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { NotificationBell } from '@/features/settings/components/Notifications';
import { cn } from '@/lib/utils';

const themeOptions: { value: Theme; label: string; icon: typeof Sun }[] = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'system', label: 'System', icon: Monitor },
  { value: 'dark', label: 'Dark', icon: Moon },
];

export function Header({ onMenuClick }: { onMenuClick: () => void }) {
  const { user, logout } = useAuth();
  const { theme, setTheme, resolvedTheme } = useTheme();
  const { isConnected } = useRealtime();
  const ThemeIcon = resolvedTheme === 'dark' ? Moon : Sun;

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-200 bg-white/90 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 sm:px-6">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open navigation" onClick={onMenuClick}>
          <Menu className="h-5 w-5" />
        </Button>
        <div className="hidden sm:block">
          <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">Regulatory Change & Compliance</p>
          <p className="text-xs text-slate-500">Monitor · Assess · Act</p>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <div
          title={isConnected ? 'Real-Time: Connected to Compliance Stream' : 'Connecting to Real-Time Stream...'}
          className="hidden md:flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
        >
          <span
            className={`inline-block h-2 w-2 rounded-full ${
              isConnected ? 'bg-emerald-500 shadow-sm shadow-emerald-500/50 animate-pulse' : 'bg-amber-400'
            }`}
          />
          <span>{isConnected ? 'Real-Time' : 'Connecting...'}</span>
        </div>
        <div className="hidden items-center rounded-md border border-slate-200 p-0.5 dark:border-slate-700 sm:flex" role="group" aria-label="Theme">
          {themeOptions.map(({ value, label, icon: Icon }) => (
            <button
              key={value}
              type="button"
              title={`${label} theme`}
              aria-label={`${label} theme`}
              aria-pressed={theme === value}
              onClick={() => setTheme(value)}
              className={cn(
                'rounded p-1.5 text-slate-400 transition-colors hover:text-slate-700 dark:hover:text-slate-200',
                theme === value && 'bg-slate-100 text-brand-600 dark:bg-slate-800 dark:text-brand-400',
              )}
            >
              <Icon className="h-3.5 w-3.5" />
            </button>
          ))}
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="sm:hidden"
          aria-label="Toggle dark mode"
          onClick={() => setTheme(resolvedTheme === 'dark' ? 'light' : 'dark')}
        >
          <ThemeIcon className="h-4 w-4" />
        </Button>
        <Link
          to="/profile"
          aria-label="Open profile settings"
          className="hidden items-center gap-2 rounded-md px-1 py-1 text-right transition-colors hover:bg-slate-100 dark:hover:bg-slate-800 sm:flex"
        >
          <div className="text-right">
            <p className="text-xs font-semibold text-slate-800 dark:text-slate-100" data-testid="header-user-name">
              {user?.name ?? 'User'}
            </p>
            <Badge tone="blue" className="mt-0.5 block text-center">
              {user?.role?.replace('_', ' ') ?? '—'}
            </Badge>
          </div>
          <Avatar name={user?.name ?? 'User'} src={user?.avatar_url} size="sm" data-testid="header-avatar" />
        </Link>
        <NotificationBell />
        <Button variant="ghost" size="icon" aria-label="Log out" title="Log out" onClick={logout}>
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
