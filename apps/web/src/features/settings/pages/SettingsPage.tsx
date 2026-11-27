import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card, CardContent } from '@/components/ui/card';
import { Tabs } from '@/components/ui/tabs';
import { useAuth } from '@/lib/auth';
import { AppearancePanel } from '../components/AppearancePanel';
import { ConfigurationPanel } from '../components/ConfigurationPanel';
import { SettingHistoryPanel } from '../components/SettingHistoryPanel';
import { UserManagementPanel } from '../components/UserManagementPanel';

export function SettingsPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState('configuration');
  const isAdmin = user?.role === 'ADMIN';

  return (
    <>
      <PageHeader
        title="Settings"
        description="Administrative configuration, user access, audit history, and display preferences."
      />

      {!isAdmin ? (
        <>
          <Card className="mb-4" data-testid="admin-access-required">
            <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
              <div className="flex items-start gap-3">
                <ShieldAlert className="mt-0.5 h-5 w-5 text-amber-600 dark:text-amber-400" />
                <div>
                  <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">Administrator access required</p>
                  <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                    Your role ({user?.role?.replace('_', ' ') ?? 'unknown'}) can view application preferences but cannot
                    read or change administrative configuration.
                  </p>
                </div>
              </div>
              <Link
                to="/profile"
                className="inline-flex h-8 items-center rounded-md border border-slate-300 px-3 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-600 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Open profile settings
              </Link>
            </CardContent>
          </Card>
          <AppearancePanel />
        </>
      ) : (
        <Tabs
          value={tab}
          onChange={setTab}
          items={[
            { id: 'configuration', label: 'Configuration', content: <ConfigurationPanel /> },
            { id: 'users', label: 'User management', content: <UserManagementPanel /> },
            { id: 'history', label: 'Change history', content: <SettingHistoryPanel /> },
            { id: 'appearance', label: 'Appearance', content: <AppearancePanel /> },
          ]}
        />
      )}
    </>
  );
}
