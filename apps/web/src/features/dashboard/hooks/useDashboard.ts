import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { queryKeys } from '@/lib/query';
import {
  askQuestion,
  getComplianceStatus,
  getHealth,
  getRecentActivity,
  getRegulatorSummary,
  getReviewQueuePreview,
  getSeverityDistribution,
  getSummary,
  getUpcomingDeadlines,
} from '../services/dashboard';

export const useDashboardSummary = () =>
  useQuery({ queryKey: queryKeys.dashboard.summary, queryFn: getSummary });

export const useSeverityDistribution = () =>
  useQuery({ queryKey: queryKeys.dashboard.severity, queryFn: getSeverityDistribution });

export const useComplianceStatus = () =>
  useQuery({ queryKey: queryKeys.dashboard.compliance, queryFn: getComplianceStatus });

export const useRegulatorSummary = () =>
  useQuery({ queryKey: queryKeys.dashboard.regulators, queryFn: getRegulatorSummary });

export const useUpcomingDeadlines = () =>
  useQuery({ queryKey: queryKeys.dashboard.deadlines, queryFn: getUpcomingDeadlines });

export const useRecentActivity = () =>
  useQuery({ queryKey: queryKeys.dashboard.activity, queryFn: getRecentActivity });

export const useReviewQueuePreview = () =>
  useQuery({ queryKey: queryKeys.dashboard.reviewQueue, queryFn: getReviewQueuePreview });

export const useHealth = () => useQuery({ queryKey: queryKeys.health, queryFn: getHealth, retry: false });

export function useAskQuestion() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (question: string) => askQuestion(question),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['dashboard'] }),
  });
}
