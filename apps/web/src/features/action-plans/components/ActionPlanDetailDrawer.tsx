import { useEffect } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Drawer, DialogSection, KeyValue } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Field, Input, Select, Textarea } from '@/components/ui/input';
import { StatusBadge } from '@/components/common/StatusBadge';
import { AsyncContent } from '@/components/common/states';
import { TableSkeleton } from '@/components/ui/skeleton';
import { formatDate, formatDateTime, stringifyUnknown } from '@/lib/utils';
import { useAuth } from '@/lib/auth';
import { useFinding } from '@/features/findings/hooks/useFindings';
import { useActionPlan, usePatchActionPlan } from '../hooks/useActionPlans';
import type { ActionPlan } from '@/types/api';

const schema = z.object({
  status: z.enum(['DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'BLOCKED', 'CANCELLED']),
  priority: z.enum(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']),
  assigned_owner_id: z.union([z.coerce.number().int().positive(), z.literal('')]).optional(),
  approved_due_date: z.string().min(1, 'Choose a due date'),
  completion_evidence: z.string().trim().max(2000).optional(),
  reason: z.string().trim().min(3, 'A reason is required for audit logging'),
});
type UpdateValues = z.infer<typeof schema>;

export function ActionPlanDetailDrawer({ plan, onClose }: { plan: ActionPlan | null; onClose: () => void }) {
  const id = plan?.id ?? null;
  const query = useActionPlan(id);
  const patch = usePatchActionPlan();
  const { user, isReviewer } = useAuth();
  const findingQuery = useFinding(plan?.finding_id ?? null, isReviewer);
  const citationVerified = findingQuery.data?.citations.some((citation) => citation.verified) ?? false;
  const form = useForm<UpdateValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      status: 'DRAFT',
      priority: 'MEDIUM',
      assigned_owner_id: '',
      approved_due_date: '',
      completion_evidence: '',
      reason: '',
    },
  });

  useEffect(() => {
    if (query.data) {
      form.reset({
        status: (['DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'BLOCKED', 'CANCELLED'].includes(query.data.status)
          ? query.data.status
          : 'DRAFT') as UpdateValues['status'],
        priority: (['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].includes(query.data.priority)
          ? query.data.priority
          : 'MEDIUM') as UpdateValues['priority'],
        assigned_owner_id: query.data.assigned_owner_id ?? '',
        approved_due_date: query.data.approved_due_date ?? '',
        completion_evidence: query.data.completion_evidence ?? '',
        reason: '',
      });
    }
  }, [query.data, form]);

  const submit = async (values: UpdateValues) => {
    if (!id) return;
    const statusChanged = values.status !== data?.status;
    const requestingApproval = statusChanged && values.status === 'APPROVED';
    if (requestingApproval && !citationVerified) {
      form.setError('status', { message: 'Approval requires a verified source citation' });
      return;
    }
    // Only reviewers may send APPROVED. Omit an unchanged status so control owners can edit
    // their assigned plans without accidentally attempting a reviewer-only approval.
    const payload = {
      priority: values.priority,
      assigned_owner_id: values.assigned_owner_id === '' ? null : Number(values.assigned_owner_id),
      approved_due_date: values.approved_due_date,
      completion_evidence: values.completion_evidence,
      reason: values.reason,
      ...(isReviewer || statusChanged ? { status: values.status } : {}),
    };
    await patch.mutateAsync({ id, payload });
    form.setValue('reason', '');
  };

  const data = query.data;
  const canUpdate = Boolean(
    data && (isReviewer || (user?.role === 'CONTROL_OWNER' && data.assigned_owner_id === user.id)),
  );
  const statusOptions = ['DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'BLOCKED', 'CANCELLED']
    .filter((option) => option !== 'APPROVED' || (isReviewer && citationVerified));

  return (
    <Drawer open={plan != null} onClose={onClose} title={data?.title ?? 'Action plan'} description={`Finding #${data?.finding_id ?? plan?.finding_id ?? ''}`}>
      <AsyncContent isLoading={query.isLoading} isError={query.isError} error={query.error} onRetry={() => void query.refetch()} skeleton={<TableSkeleton rows={6} columns={2} />}>
        {data && (
          <>
            <DialogSection title="Task">
              <div className="flex flex-wrap gap-2">
                <StatusBadge status={data.status} kind="action" />
                <StatusBadge status={data.priority} kind="priority" />
                {data.severity && <StatusBadge status={data.severity} kind="severity" />}
              </div>
              <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">{data.task_description ?? data.title}</p>
              <p className="text-xs text-slate-500">Finding: {stringifyUnknown(data.finding_gap)}</p>
            </DialogSection>
            <DialogSection title="Assignment">
              <KeyValue label="Owner" value={data.assigned_owner_name ?? 'Unassigned'} />
              <KeyValue label="Suggested due date" value={formatDate(data.suggested_due_date)} />
              <KeyValue label="Approved due date" value={formatDate(data.approved_due_date)} />
              <KeyValue label="Evidence required" value={data.required_evidence ?? '—'} />
              <KeyValue label="Source clause" value={data.source_clause_reference ?? '—'} />
              <KeyValue label="Created" value={formatDateTime(data.created_at)} />
            </DialogSection>
            {data.completion_evidence && (
              <DialogSection title="Completion evidence">
                <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">{data.completion_evidence}</p>
              </DialogSection>
            )}
            {canUpdate && (
              <DialogSection title="Update action plan">
                <form onSubmit={form.handleSubmit(submit)} className="space-y-3" noValidate>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Field label="Status" htmlFor="plan-status" error={form.formState.errors.status?.message}>
                      <Select id="plan-status" {...form.register('status')}>
                        {statusOptions.map((option) => (
                          <option key={option} value={option}>{option.replace(/_/g, ' ')}</option>
                        ))}
                        {!statusOptions.includes(data.status) && (
                          <option value={data.status} disabled>{data.status.replace(/_/g, ' ')} (locked)</option>
                        )}
                      </Select>
                    </Field>
                    <Field label="Priority" htmlFor="plan-priority" error={form.formState.errors.priority?.message}>
                      <Select id="plan-priority" {...form.register('priority')}>
                        <option value="CRITICAL">Critical</option><option value="HIGH">High</option>
                        <option value="MEDIUM">Medium</option><option value="LOW">Low</option>
                      </Select>
                    </Field>
                    <Field label="Owner user ID" htmlFor="plan-owner" error={form.formState.errors.assigned_owner_id?.message}>
                      <Input id="plan-owner" type="number" min={1} {...form.register('assigned_owner_id')} />
                    </Field>
                    <Field label="Approved due date" htmlFor="plan-due" error={form.formState.errors.approved_due_date?.message}>
                      <Input id="plan-due" type="date" {...form.register('approved_due_date')} />
                    </Field>
                  </div>
                  <Field label="Completion evidence" htmlFor="plan-evidence" error={form.formState.errors.completion_evidence?.message}>
                    <Textarea id="plan-evidence" rows={2} {...form.register('completion_evidence')} />
                  </Field>
                  <Field label="Reason (audit log)" htmlFor="plan-reason" error={form.formState.errors.reason?.message}>
                    <Textarea id="plan-reason" rows={2} {...form.register('reason')} />
                  </Field>
                  {isReviewer && !citationVerified && (
                    <p className="text-xs text-amber-700 dark:text-amber-400">
                      The APPROVED status is locked until the linked finding has a verified citation. Reviewers may
                      still update priority, owner, due date, and evidence.
                    </p>
                  )}
                  <Button type="submit" size="sm" loading={patch.isPending}>Save changes</Button>
                </form>
              </DialogSection>
            )}
            {!canUpdate && (
              <p className="text-xs text-slate-500">
                Only reviewers or the assigned control owner may update this action plan.
              </p>
            )}
          </>
        )}
      </AsyncContent>
    </Drawer>
  );
}
