import { useState } from 'react';
import { Link } from 'react-router-dom';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CalendarClock,
  ClipboardCheck,
  FileSearch,
  FileText,
  ListChecks,
  Sparkles,
} from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Field, Input } from '@/components/ui/input';
import { StatCard } from '@/components/common/StatCard';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { StatusBadge } from '@/components/common/StatusBadge';
import { BarDistributionCard, PieDistributionCard } from '@/components/charts/DistributionChart';
import { TableSkeleton } from '@/components/ui/skeleton';
import { formatDate, formatDateTime, stringifyUnknown } from '@/lib/utils';
import { toNamedCounts } from '@/lib/normalize';
import { useToast } from '@/components/feedback/toast';
import {
  useAskQuestion,
  useComplianceStatus,
  useDashboardSummary,
  useRecentActivity,
  useRegulatorSummary,
  useReviewQueuePreview,
  useSeverityDistribution,
  useUpcomingDeadlines,
} from '../hooks/useDashboard';

const questionSchema = z.object({ question: z.string().trim().min(5, 'Enter at least 5 characters') });
type QuestionValues = z.infer<typeof questionSchema>;

export function DashboardPage() {
  const summary = useDashboardSummary();
  const severity = useSeverityDistribution();
  const compliance = useComplianceStatus();
  const regulators = useRegulatorSummary();
  const deadlines = useUpcomingDeadlines();
  const activity = useRecentActivity();
  const reviewQueue = useReviewQueuePreview();
  const ask = useAskQuestion();
  const { notify } = useToast();
  const [answer, setAnswer] = useState<{ question: string; result: NonNullable<ReturnType<typeof useAskQuestion>['data']> } | null>(null);

  const form = useForm<QuestionValues>({
    resolver: zodResolver(questionSchema),
    defaultValues: { question: '' },
  });

  const submitQuestion = async (values: QuestionValues) => {
    try {
      const result = await ask.mutateAsync(values.question);
      setAnswer({ question: values.question, result });
    } catch (error) {
      notify(error instanceof Error ? error.message : 'Question failed', 'error');
    }
  };

  const kpis = [
    { label: 'Documents', value: summary.data?.total_documents ?? 0, icon: FileText, tone: 'brand' as const, hint: 'Regulations ingested' },
    { label: 'Obligations', value: summary.data?.total_obligations ?? 0, icon: ListChecks, tone: 'brand' as const, hint: 'Extracted clauses' },
    { label: 'Open Findings', value: summary.data?.open_findings ?? 0, icon: FileSearch, tone: 'amber' as const, hint: 'Require review' },
    { label: 'Critical Findings', value: summary.data?.critical_findings ?? 0, icon: AlertTriangle, tone: 'red' as const, hint: 'Highest severity' },
    { label: 'Pending Approvals', value: summary.data?.pending_approvals ?? 0, icon: ClipboardCheck, tone: 'amber' as const, hint: 'Awaiting decision' },
    { label: 'Overdue Actions', value: summary.data?.overdue_action_items ?? 0, icon: CalendarClock, tone: 'red' as const, hint: 'Past approved due date' },
  ];

  return (
    <>
      <PageHeader
        title="Compliance Dashboard"
        description="A live view of regulatory intake, analysis coverage, findings, and remediation workload."
        actions={
          <Link to="/review">
            <Button variant="outline" size="sm">
              Open review queue <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {kpis.map((kpi) => (
          <StatCard key={kpi.label} {...kpi} loading={summary.isLoading} />
        ))}
      </div>
      {summary.isError && (
        <div className="mt-4">
          <AsyncContent
            isLoading={false}
            isError
            error={summary.error}
            onRetry={() => void summary.refetch()}
            skeleton={null}
          >
            {null}
          </AsyncContent>
        </div>
      )}

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <BarDistributionCard
          title="Findings by severity"
          description="Distribution of open and reviewed findings"
          data={toNamedCounts(severity.data)}
          loading={severity.isLoading}
        />
        <PieDistributionCard
          title="Compliance status"
          description="Coverage across extracted obligations"
          data={toNamedCounts(compliance.data)}
          loading={compliance.isLoading}
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Upcoming deadlines</CardTitle>
            <CardDescription>Next 90 days across findings and action plans</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <AsyncContent
              isLoading={deadlines.isLoading}
              isError={deadlines.isError}
              error={deadlines.error}
              onRetry={() => void deadlines.refetch()}
              isEmpty={deadlines.data?.length === 0}
              emptyTitle="No upcoming deadlines"
              skeleton={<TableSkeleton rows={4} columns={3} />}
            >
              <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                {deadlines.data?.map((item) => (
                  <li key={`${item.kind}-${item.id}`} className="flex items-center justify-between gap-3 px-5 py-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-800 dark:text-slate-100">{item.title}</p>
                      <p className="text-xs text-slate-500">{formatDate(item.due_date)} · {item.kind}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      {item.severity && <StatusBadge status={item.severity} kind="severity" />}
                      <StatusBadge status={item.status} kind="action" />
                    </div>
                  </li>
                ))}
              </ul>
            </AsyncContent>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Review queue</CardTitle>
            <CardDescription>Findings waiting for approval</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <AsyncContent
              isLoading={reviewQueue.isLoading}
              isError={reviewQueue.isError}
              error={reviewQueue.error}
              onRetry={() => void reviewQueue.refetch()}
              isEmpty={reviewQueue.data?.length === 0}
              emptyTitle="Queue is clear"
              skeleton={<TableSkeleton rows={4} columns={3} />}
            >
              <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                {reviewQueue.data?.map((item) => (
                  <li key={item.id} className="px-5 py-3">
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <Link to="/review" className="text-xs font-medium text-brand-600 hover:underline dark:text-brand-400">
                        Finding #{item.id}
                      </Link>
                      <StatusBadge status={item.severity} kind="severity" />
                    </div>
                    <p className="line-clamp-2 text-xs text-slate-600 dark:text-slate-300">{item.obligation_text}</p>
                    <div className="mt-1 flex items-center gap-2">
                      <StatusBadge status={item.citation_status} kind="citation" />
                      {item.regulator && <Badge tone="slate">{item.regulator}</Badge>}
                    </div>
                  </li>
                ))}
              </ul>
            </AsyncContent>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Regulator coverage</CardTitle>
            <CardDescription>Documents, obligations, and findings by regulator</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <AsyncContent
              isLoading={regulators.isLoading}
              isError={regulators.isError}
              error={regulators.error}
              onRetry={() => void regulators.refetch()}
              isEmpty={regulators.data?.length === 0}
              emptyTitle="No regulator data"
              skeleton={<TableSkeleton rows={4} columns={3} />}
            >
              <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                {regulators.data?.map((item) => (
                  <li key={item.regulator} className="flex items-center justify-between gap-3 px-5 py-3 text-sm">
                    <span className="font-medium text-slate-800 dark:text-slate-100">{item.regulator}</span>
                    <span className="text-xs text-slate-500">
                      {item.documents} docs · {item.obligations} obligations · {item.findings} findings
                    </span>
                  </li>
                ))}
              </ul>
            </AsyncContent>
          </CardContent>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Recent activity</CardTitle>
          <CardDescription>Latest recorded audit events</CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <AsyncContent
            isLoading={activity.isLoading}
            isError={activity.isError}
            error={activity.error}
            onRetry={() => void activity.refetch()}
            isEmpty={activity.data?.length === 0}
            emptyTitle="No activity yet"
            skeleton={<TableSkeleton rows={3} columns={3} />}
          >
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {activity.data?.map((item) => (
                <li key={item.id} className="flex flex-wrap justify-between gap-2 px-5 py-2.5 text-xs">
                  <span className="text-slate-700 dark:text-slate-200">
                    <strong>{item.user_name ?? 'System'}</strong> {item.action.replace(/_/g, ' ').toLowerCase()}{' '}
                    <Badge tone="slate">{item.entity_type}</Badge> {String(item.entity_id)}
                  </span>
                  <span className="text-slate-400">{formatDateTime(item.timestamp)}</span>
                </li>
              ))}
            </ul>
          </AsyncContent>
        </CardContent>
      </Card>

      <Card className="mt-6 border-brand-200 dark:border-brand-900">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-brand-600" /> Ask Copilot
          </CardTitle>
          <CardDescription>Ground-answer questions over ingested regulatory content.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={form.handleSubmit(submitQuestion)} className="flex flex-col gap-3 sm:flex-row sm:items-start">
            <div className="flex-1">
              <Field label="Question" htmlFor="qa-question" error={form.formState.errors.question?.message}>
                <Input id="qa-question" placeholder="What are the reporting obligations under this circular?" {...form.register('question')} />
              </Field>
            </div>
            <Button type="submit" className="sm:mt-6" loading={ask.isPending}>
              <Sparkles className="h-3.5 w-3.5" /> Ask
            </Button>
          </form>
          {answer && (
            <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-800/50">
              <p className="text-xs font-semibold text-slate-500">{answer.question}</p>
              <p className="mt-2 whitespace-pre-wrap text-sm text-slate-800 dark:text-slate-100">{answer.result.answer}</p>
              {answer.result.insufficient_evidence && (
                <p className="mt-2 flex items-center gap-1 text-xs text-amber-700 dark:text-amber-400">
                  <AlertTriangle className="h-3.5 w-3.5" /> Insufficient evidence in the ingested documents.
                </p>
              )}
              <details className="mt-2 text-xs text-slate-500">
                <summary className="cursor-pointer">Sources</summary>
                <pre className="mt-1 max-h-52 overflow-auto whitespace-pre-wrap font-mono text-[11px]">
                  {stringifyUnknown(answer.result.citations)}
                </pre>
              </details>
            </div>
          )}
          <div className="mt-4">
            <DisclaimerBanner>
              Copilot answers are generated from synthetic data and may be incomplete. Always verify against the cited
              source before taking action.
            </DisclaimerBanner>
          </div>
        </CardContent>
      </Card>
    </>
  );
}
