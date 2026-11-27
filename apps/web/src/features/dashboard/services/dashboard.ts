import { apiFetch } from '@/lib/api';
import type {
  ActivityItem,
  DeadlineItem,
  DashboardSummary,
  HealthResponse,
  NamedCount,
  QaResponse,
  RegulatorSummary,
  ReviewQueueItem,
} from '@/types/api';

export const getSummary = () => apiFetch<DashboardSummary>('/dashboard/summary');
export const getSeverityDistribution = () => apiFetch<NamedCount[]>('/dashboard/severity-distribution');
export const getComplianceStatus = () => apiFetch<NamedCount[]>('/dashboard/compliance-status');
export const getRegulatorSummary = () => apiFetch<RegulatorSummary[]>('/dashboard/regulator-summary');
export const getUpcomingDeadlines = () => apiFetch<DeadlineItem[]>('/dashboard/upcoming-deadlines');
export const getRecentActivity = () => apiFetch<ActivityItem[]>('/dashboard/recent-activity');
export const getReviewQueuePreview = () => apiFetch<ReviewQueueItem[]>('/dashboard/review-queue');
export const getHealth = () => apiFetch<HealthResponse>('/health', { auth: false });
export const askQuestion = (question: string) =>
  apiFetch<QaResponse>('/qa/ask', { method: 'POST', body: { question } });
