import { QueryClient } from '@tanstack/react-query';

export const queryKeys = {
  me: ['auth', 'me'] as const,
  health: ['health'] as const,
  dashboard: {
    summary: ['dashboard', 'summary'] as const,
    severity: ['dashboard', 'severity'] as const,
    compliance: ['dashboard', 'compliance'] as const,
    regulators: ['dashboard', 'regulators'] as const,
    deadlines: ['dashboard', 'deadlines'] as const,
    activity: ['dashboard', 'activity'] as const,
    reviewQueue: ['dashboard', 'review-queue'] as const,
  },
  regulations: (params: Record<string, unknown>) => ['regulations', params] as const,
  clauses: (id: number) => ['regulations', id, 'clauses'] as const,
  obligations: (params: Record<string, unknown>) => ['obligations', params] as const,
  policies: ['policies'] as const,
  controls: ['controls'] as const,
  findings: (params: Record<string, unknown>) => ['findings', params] as const,
  finding: (id: number) => ['findings', id] as const,
  actionPlans: (params: Record<string, unknown>) => ['action-plans', params] as const,
  actionPlan: (id: number) => ['action-plans', id] as const,
  auditLogs: (params: Record<string, unknown>) => ['audit-logs', params] as const,
  adminSettings: ['admin', 'settings'] as const,
  settingHistory: (params: Record<string, unknown>) => ['admin', 'settings', 'history', params] as const,
  settingVersions: ['admin', 'settings', 'versions'] as const,
  adminUsers: ['admin', 'users'] as const,
  profile: ['profile'] as const,
  notifications: ['notifications'] as const,
};

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 15_000,
    },
  },
});
