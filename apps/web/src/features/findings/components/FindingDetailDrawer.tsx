import { useEffect } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Drawer, DialogSection, KeyValue } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Field, Input, Select, Textarea } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { StatusBadge } from '@/components/common/StatusBadge';
import { ConfidenceBar } from '@/components/common/ConfidenceBar';
import { CitationCard } from '@/components/common/CitationCard';
import { AsyncContent } from '@/components/common/states';
import { TableSkeleton } from '@/components/ui/skeleton';
import { formatDate, formatDateTime, stringifyUnknown } from '@/lib/utils';
import { useAuth } from '@/lib/auth';
import { useFinding, usePatchFinding } from '../hooks/useFindings';
import type { Finding } from '@/types/api';

const patchSchema = z.object({
  severity: z.enum(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']),
  due_date: z.string().min(1, 'Choose a due date'),
  reason: z.string().trim().min(3, 'A reason is required for audit logging'),
});
type PatchValues = z.infer<typeof patchSchema>;

export function FindingDetailDrawer({ finding, onClose }: { finding: Finding | null; onClose: () => void }) {
  const id = finding?.id ?? null;
  const { isReviewer } = useAuth();
  const query = useFinding(id, isReviewer);
  const patch = usePatchFinding();
  const form = useForm<PatchValues>({
    resolver: zodResolver(patchSchema),
    defaultValues: { severity: 'MEDIUM', due_date: '', reason: '' },
  });

  useEffect(() => {
    if (query.data) {
      form.reset({
        severity: (['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].includes(query.data.severity)
          ? query.data.severity
          : 'MEDIUM') as PatchValues['severity'],
        due_date: query.data.due_date ?? '',
        reason: '',
      });
    }
  }, [query.data, form]);

  const data = query.data;

  const submit = async (values: PatchValues) => {
    if (!id) return;
    await patch.mutateAsync({ id, payload: { severity: values.severity, due_date: values.due_date, reason: values.reason } });
    form.setValue('reason', '');
  };

  if (finding && !isReviewer) {
    return (
      <Drawer open onClose={onClose} title={`Finding #${finding.id}`}>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-800/50 dark:text-slate-300" role="note">
          Finding detail is restricted to administrators and compliance officers. The list view remains available to
          your role.
        </div>
      </Drawer>
    );
  }

  return (
    <Drawer
      open={finding != null}
      onClose={onClose}
      title={`Finding #${finding?.id ?? ''}`}
      description={data?.document_title ?? finding?.document_title ?? undefined}
    >
      <AsyncContent
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        onRetry={() => void query.refetch()}
        skeleton={<TableSkeleton rows={8} columns={2} />}
      >
        {data && (
          <>
            <DialogSection title="Gap">
              <div className="flex flex-wrap gap-2">
                <StatusBadge status={data.severity} kind="severity" />
                <StatusBadge status={data.review_status} kind="review" />
                <StatusBadge status={data.citation_status} kind="citation" />
                <StatusBadge status={data.mapping_status} kind="mapping" />
              </div>
              <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">{data.gap_description}</p>
              <p className="text-xs text-slate-500">Type: {data.gap_type ?? '—'}</p>
            </DialogSection>

            <DialogSection title="Obligation">
              <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">{data.obligation_text}</p>
              <div className="mt-3"><ConfidenceBar value={data.confidence_score} /></div>
              <KeyValue label="Clause" value={data.clause_number ?? '—'} />
              <KeyValue label="Regulator" value={data.regulator ?? '—'} />
              <KeyValue label="Target due date" value={formatDate(data.target_due_date)} />
              <KeyValue label="Approved due date" value={formatDate(data.due_date)} />
            </DialogSection>

            <DialogSection title="Rationale">
              <p className="whitespace-pre-wrap text-sm">{data.rationale ?? 'No rationale recorded.'}</p>
            </DialogSection>

            <DialogSection title="Mapped policy & control">
              <KeyValue label="Policy" value={data.policy_name ?? 'Unmapped'} />
              <KeyValue label="Control" value={data.control_name ?? 'Unmapped'} />
            </DialogSection>

            <DialogSection title={`Citations (${data.citations.length})`}>
              {data.citations.length === 0 ? (
                <p className="text-sm text-slate-500">No citations attached to this finding.</p>
              ) : (
                data.citations.map((citation, index) => <CitationCard key={index} citation={citation} />)
              )}
            </DialogSection>

            <DialogSection title={`Review history (${data.reviews.length})`}>
              {data.reviews.length === 0 ? (
                <p className="text-sm text-slate-500">No reviews recorded yet.</p>
              ) : (
                <ul className="space-y-2">
                  {data.reviews.map((review) => (
                    <li key={review.id} className="rounded-md border border-slate-200 p-3 text-xs dark:border-slate-700">
                      <div className="flex flex-wrap justify-between gap-2">
                        <span className="font-semibold text-slate-800 dark:text-slate-100">{review.action.replace(/_/g, ' ')}</span>
                        <span className="text-slate-400">{formatDateTime(review.created_at)}</span>
                      </div>
                      <p className="mt-1 text-slate-600 dark:text-slate-300">{review.reviewer_name ?? 'System'} · {review.comments ?? review.reason ?? '—'}</p>
                      {review.new_values && (
                        <pre className="mt-1 max-h-32 overflow-auto font-mono text-[10px] text-slate-500">
                          {stringifyUnknown(review.new_values)}
                        </pre>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </DialogSection>

            <DialogSection title={`Related actions (${data.actions.length})`}>
              {data.actions.length === 0 ? (
                <p className="text-sm text-slate-500">No action plans generated for this finding.</p>
              ) : (
                <ul className="space-y-2">
                  {data.actions.map((action) => (
                    <li key={action.id} className="rounded-md border border-slate-200 p-3 text-xs dark:border-slate-700">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-medium text-slate-800 dark:text-slate-100">{action.title}</span>
                        <StatusBadge status={action.status} kind="action" />
                      </div>
                      <p className="mt-1 text-slate-500">{action.assigned_owner_name ?? 'Unassigned'} · {formatDate(action.approved_due_date ?? action.suggested_due_date)}</p>
                    </li>
                  ))}
                </ul>
              )}
            </DialogSection>

            {isReviewer && (
              <DialogSection title="Adjust severity & due date">
                <form onSubmit={form.handleSubmit(submit)} className="space-y-3" noValidate>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Field label="Severity" htmlFor="finding-severity" error={form.formState.errors.severity?.message}>
                      <Select id="finding-severity" {...form.register('severity')}>
                        <option value="CRITICAL">Critical</option>
                        <option value="HIGH">High</option>
                        <option value="MEDIUM">Medium</option>
                        <option value="LOW">Low</option>
                      </Select>
                    </Field>
                    <Field label="Due date" htmlFor="finding-due" error={form.formState.errors.due_date?.message}>
                      <Input id="finding-due" type="date" {...form.register('due_date')} />
                    </Field>
                  </div>
                  <Field label="Reason (audit log)" htmlFor="finding-reason" error={form.formState.errors.reason?.message}>
                    <Textarea id="finding-reason" rows={2} placeholder="Explain the adjustment" {...form.register('reason')} />
                  </Field>
                  <Button type="submit" size="sm" loading={patch.isPending}>Save adjustment</Button>
                </form>
              </DialogSection>
            )}
            {!isReviewer && <Badge tone="slate">Read-only: reviewers only may adjust findings</Badge>}
          </>
        )}
      </AsyncContent>
    </Drawer>
  );
}
