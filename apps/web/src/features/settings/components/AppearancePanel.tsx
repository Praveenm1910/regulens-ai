import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { DialogSection, KeyValue } from '@/components/ui/dialog';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { TableSkeleton } from '@/components/ui/skeleton';
import { API_BASE_URL } from '@/lib/api';
import { DEMO_EMAIL, DEMO_PASSWORD } from '@/lib/auth';
import { useTheme, type Theme } from '@/lib/theme';
import { cn } from '@/lib/utils';
import { useHealth } from '../hooks/useSettings';

const themes: { value: Theme; label: string; description: string }[] = [
  { value: 'light', label: 'Light', description: 'Bright compliance console theme (default)' },
  { value: 'dark', label: 'Dark', description: 'Low-light theme' },
  { value: 'system', label: 'System', description: 'Follow operating system preference' },
];

export function AppearancePanel() {
  const { theme, resolvedTheme, setTheme } = useTheme();
  const health = useHealth();

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Appearance</CardTitle>
          <CardDescription>Preference is saved in localStorage.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {themes.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => setTheme(option.value)}
                aria-pressed={theme === option.value}
                className={cn(
                  'flex w-full items-center justify-between rounded-lg border px-4 py-3 text-left transition-colors',
                  theme === option.value
                    ? 'border-brand-500 bg-brand-50 dark:bg-brand-950/40'
                    : 'border-slate-200 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800/50',
                )}
              >
                <span>
                  <span className="block text-sm font-medium text-slate-800 dark:text-slate-100">{option.label}</span>
                  <span className="block text-xs text-slate-500">{option.description}</span>
                </span>
                {theme === option.value && <Badge tone="blue">Selected</Badge>}
              </button>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500">Currently applied: {resolvedTheme}</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>API &amp; runtime</CardTitle>
          <CardDescription>Non-sensitive configuration reported by the backend.</CardDescription>
        </CardHeader>
        <CardContent>
          <AsyncContent
            isLoading={health.isLoading}
            isError={health.isError}
            error={health.error}
            onRetry={() => void health.refetch()}
            skeleton={<TableSkeleton rows={4} columns={2} />}
          >
            <DialogSection title="Backend health">
              <KeyValue label="API base URL" value={<code className="text-xs">{API_BASE_URL}</code>} />
              <KeyValue label="Application name" value={String(health.data?.app_name ?? '—')} />
              <KeyValue label="Health status" value={health.data?.status ?? '—'} />
              <KeyValue label="Environment" value={health.data?.app_env ?? 'Not reported'} />
              <KeyValue label="LLM provider" value={health.data?.llm_provider ?? 'Not reported'} />
              <KeyValue label="Demo mode" value={health.data?.demo_mode ? 'Enabled' : 'Disabled or not reported'} />
              <KeyValue
                label="Confidence threshold"
                value={health.data?.confidence_threshold != null ? String(health.data.confidence_threshold) : '—'}
              />
            </DialogSection>
          </AsyncContent>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Demo access</CardTitle>
          <CardDescription>Local demonstration credentials.</CardDescription>
        </CardHeader>
        <CardContent>
          <DialogSection title="Credentials">
            <KeyValue label="Email" value={<code className="text-xs">{DEMO_EMAIL}</code>} />
            <KeyValue label="Password" value={<code className="text-xs">{DEMO_PASSWORD}</code>} />
          </DialogSection>
          <DisclaimerBanner>
            All records are synthetic. Do not use this console for real regulatory determinations. No API keys or secrets
            are displayed here.
          </DisclaimerBanner>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="flex flex-wrap items-center justify-between gap-3 p-5">
          <div>
            <p className="text-sm font-medium text-slate-800 dark:text-slate-100">Session</p>
            <p className="text-xs text-slate-500">
              JWT is stored locally as <code>regulens_token</code> and sent as a Bearer token.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={() => window.location.reload()}>Refresh session</Button>
        </CardContent>
      </Card>
    </div>
  );
}
