import { Bell, CheckCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { AsyncContent } from '@/components/common/states';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { formatDateTime } from '@/lib/utils';
import { useMarkNotificationRead, useNotifications } from '../hooks/useProfile';

export function NotificationBell() {
  const notifications = useNotifications();
  const unread = notifications.data?.filter((item) => !item.is_read).length ?? 0;
  return (
    <Link
      to="/profile#notifications"
      aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
      className="relative rounded-md p-2 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
    >
      <Bell className="h-4 w-4" />
      {unread > 0 && (
        <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-semibold text-white">
          {unread}
        </span>
      )}
    </Link>
  );
}

export function NotificationPanel() {
  const notifications = useNotifications();
  const markRead = useMarkNotificationRead();

  return (
    <Card id="notifications">
      <CardHeader>
        <CardTitle>Notifications</CardTitle>
        <CardDescription>In-app events enabled by the notification configuration.</CardDescription>
      </CardHeader>
      <CardContent>
        <AsyncContent
          isLoading={notifications.isLoading}
          isError={notifications.isError}
          error={notifications.error}
          isEmpty={notifications.data?.length === 0}
          emptyTitle="No notifications"
          emptyDescription="Review decisions and configuration changes will appear here when enabled."
          onRetry={() => void notifications.refetch()}
        >
          <div className="space-y-2">
            {notifications.data?.map((item) => (
              <div
                key={item.id}
                data-testid={`notification-${item.id}`}
                className={`flex items-start justify-between gap-3 rounded-lg border px-3 py-2.5 ${item.is_read ? 'border-slate-200 dark:border-slate-800' : 'border-brand-200 bg-brand-50/60 dark:border-brand-900 dark:bg-brand-950/30'}`}
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{item.title}</p>
                    <Badge tone={item.is_read ? 'slate' : 'blue'}>{item.event.replace('_', ' ')}</Badge>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-600 dark:text-slate-300">{item.message}</p>
                  <p className="mt-1 text-[11px] text-slate-400">{formatDateTime(item.created_at)}</p>
                </div>
                {!item.is_read && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Mark ${item.title} as read`}
                    disabled={markRead.isPending}
                    onClick={() => void markRead.mutateAsync(item.id)}
                  >
                    <CheckCheck className="h-4 w-4" />
                  </Button>
                )}
              </div>
            ))}
          </div>
        </AsyncContent>
      </CardContent>
    </Card>
  );
}
