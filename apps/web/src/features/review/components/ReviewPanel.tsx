import { useEffect, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { AlertTriangle, CheckCircle2, RotateCcw, Save, XCircle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input, Select, Textarea } from '@/components/ui/input';
import { Tabs } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { StatusBadge } from '@/components/common/StatusBadge';
import { ConfidenceBar } from '@/components/common/ConfidenceBar';
import { CitationCard } from '@/components/common/CitationCard';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { formatDate, formatDateTime } from '@/lib/utils';
import { useFinding } from '@/features/findings/hooks/useFindings';
import { useAuth } from '@/lib/auth';
import {
  useApproveFinding,
  useEditFinding,
  useRejectFinding,
  useRequestReanalysis,
  useReviewHistory,
} from '../hooks/useReview';

const severityOption = z.enum(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']).or(z.literal('')).optional();
const approveSchema = z.object({
  comments: z.string().trim().max(1000).optional(),
  due_date: z.string().optional(),
  // The select emits '' for "Keep current"; treat that as "no override".
  severity: severityOption,
});
const rejectSchema = z.object({ reason: z.string().trim().min(3, 'A rejection reason is required') });
const editSchema = z.object({
  severity: z.enum(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']),
  gap_description: z.string().trim().min(10, 'Describe the corrected gap'),
  due_date: z.string().optional(),
  reason: z.string().trim().min(3, 'A reason is required'),
});
const reanalysisSchema = z.object({ reason: z.string().trim().min(3, 'Explain what should be reanalyzed') });

type ApproveValues = z.infer<typeof approveSchema>;
type RejectValues = z.infer<typeof rejectSchema>;
type EditValues = z.infer<typeof editSchema>;
type ReanalysisValues = z.infer<typeof reanalysisSchema>;

export function ReviewPanel({ findingId, onDone }: { findingId: number; onDone: () => void }) {
  const { isReviewer } = useAuth();
  const findingQuery = useFinding(findingId, isReviewer);
  const historyQuery = useReviewHistory(findingId);
  const approve = useApproveFinding();
  const reject = useRejectFinding();
  const edit = useEditFinding();
  const reanalysis = useRequestReanalysis();
  const [tab, setTab] = useState('approve');

  const approveForm = useForm<ApproveValues>({ resolver: zodResolver(approveSchema), defaultValues: { comments: '', due_date: '', severity: undefined } });
  const rejectForm = useForm<RejectValues>({ resolver: zodResolver(rejectSchema), defaultValues: { reason: '' } });
  const editForm = useForm<EditValues>({
    resolver: zodResolver(editSchema),
    defaultValues: { severity: 'MEDIUM', gap_description: '', due_date: '', reason: '' },
  });
  const reanalysisForm = useForm<ReanalysisValues>({ resolver: zodResolver(reanalysisSchema), defaultValues: { reason: '' } });

  const data = findingQuery.data;

  useEffect(() => {
    if (data) {
      editForm.reset({
        severity: (['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].includes(data.severity) ? data.severity : 'MEDIUM') as EditValues['severity'],
        gap_description: data.gap_description,
        due_date: data.due_date ?? '',
        reason: '',
      });
    }
  }, [data, editForm]);

  const verified = data?.citations.some((citation) => citation.verified) ?? false;
  const citationBlocked = !verified;

  const afterSuccess = () => {
    approveForm.reset(); rejectForm.reset(); editForm.reset(); reanalysisForm.reset();
    onDone();
  };

  const submitApprove = async (values: ApproveValues) => {
    await approve.mutateAsync({
      id: findingId,
      payload: {
        comments: values.comments,
        due_date: values.due_date || undefined,
        severity: values.severity || undefined,
      },
    });
    afterSuccess();
  };
  const submitReject = async (values: RejectValues) => {
    await reject.mutateAsync({ id: findingId, payload: { reason: values.reason } });
    afterSuccess();
  };
  const submitEdit = async (values: EditValues) => {
    await edit.mutateAsync({
      id: findingId,
      payload: {
        severity: values.severity,
        gap_description: values.gap_description,
        due_date: values.due_date || undefined,
        reason: values.reason,
      },
    });
    afterSuccess();
  };
  const submitReanalysis = async (values: ReanalysisValues) => {
    await reanalysis.mutateAsync({ id: findingId, payload: { reason: values.reason } });
    afterSuccess();
  };

  if (!isReviewer) {
    return (
      <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-800/50 dark:text-slate-300" role="note">
        Finding detail and review actions require administrator or compliance officer access.
      </div>
    );
  }

  return (
    <AsyncContent
      isLoading={findingQuery.isLoading}
      isError={findingQuery.isError}
      error={findingQuery.error}
      onRetry={() => void findingQuery.refetch()}
    >
      {data && (
        <div className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle className="flex flex-wrap items-center gap-2">
                Finding #{data.id}
                <StatusBadge status={data.severity} kind="severity" />
                <StatusBadge status={data.review_status} kind="review" />
                <StatusBadge status={data.citation_status} kind="citation" />
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div>
                <p className="detail-label">Gap description</p>
                <p className="mt-1 whitespace-pre-wrap text-sm text-slate-700 dark:text-slate-300">{data.gap_description}</p>
              </div>
              <div>
                <p className="detail-label">Obligation</p>
                <p className="mt-1 whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">{data.obligation_text}</p>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <ConfidenceBar value={data.confidence_score} />
                <div className="text-xs text-slate-600 dark:text-slate-300">
                  <p>Regulator: {data.regulator ?? '—'}</p>
                  <p>Clause: {data.clause_number ?? '—'}</p>
                  <p>Policy: {data.policy_name ?? 'Unmapped'}</p>
                  <p>Control: {data.control_name ?? 'Unmapped'}</p>
                  <p>Target due date: {formatDate(data.target_due_date)}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Source citations</p>
            {data.citations.length === 0 ? (
              <DisclaimerBanner>No citation is attached. Approval is disabled.</DisclaimerBanner>
            ) : (
              <div className="grid gap-3 lg:grid-cols-2">
                {data.citations.map((citation, index) => <CitationCard key={index} citation={citation} />)}
              </div>
            )}
          </div>

          <Card>
            <CardHeader><CardTitle>Review history</CardTitle></CardHeader>
            <CardContent className="p-0">
              <AsyncContent
                isLoading={historyQuery.isLoading}
                isError={historyQuery.isError}
                error={historyQuery.error}
                onRetry={() => void historyQuery.refetch()}
                isEmpty={historyQuery.data?.length === 0}
                emptyTitle="No review history"
              >
                <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                  {historyQuery.data?.map((entry) => (
                    <li key={entry.id} className="px-5 py-2.5 text-xs">
                      <div className="flex justify-between gap-3">
                        <span className="font-semibold text-slate-800 dark:text-slate-100">{entry.action.replace(/_/g, ' ')} · {entry.reviewer_name ?? 'System'}</span>
                        <span className="text-slate-400">{formatDateTime(entry.created_at)}</span>
                      </div>
                      <p className="mt-1 text-slate-500">{entry.comments ?? entry.reason ?? '—'}</p>
                    </li>
                  ))}
                </ul>
              </AsyncContent>
            </CardContent>
          </Card>

          {!isReviewer ? (
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
                  <Badge tone="slate">Read-only access</Badge>
                  Only administrators and compliance officers can review findings.
                </div>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardHeader><CardTitle>Review decision</CardTitle></CardHeader>
              <CardContent>
                {citationBlocked && (
                  <div className="mb-4 flex items-start gap-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200" role="alert">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>
                      Approval is disabled: this finding has no verified citation. Request reanalysis or reject with a
                      reason until the source citation is verified.
                    </span>
                  </div>
                )}
                <Tabs
                  value={tab}
                  onChange={setTab}
                  items={[
                    {
                      id: 'approve',
                      label: 'Approve',
                      content: (
                        <form onSubmit={approveForm.handleSubmit(submitApprove)} className="space-y-3" noValidate>
                          <div className="grid gap-3 sm:grid-cols-2">
                            <Field label="Severity override" htmlFor="approve-severity">
                              <Select id="approve-severity" {...approveForm.register('severity')}>
                                <option value="">Keep current</option>
                                <option value="CRITICAL">Critical</option><option value="HIGH">High</option>
                                <option value="MEDIUM">Medium</option><option value="LOW">Low</option>
                              </Select>
                            </Field>
                            <Field label="Approved due date" htmlFor="approve-due">
                              <Input id="approve-due" type="date" {...approveForm.register('due_date')} />
                            </Field>
                          </div>
                          <Field label="Comments" htmlFor="approve-comments" error={approveForm.formState.errors.comments?.message}>
                            <Textarea id="approve-comments" rows={2} {...approveForm.register('comments')} />
                          </Field>
                          <Button type="submit" disabled={citationBlocked} loading={approve.isPending} data-testid="approve-finding">
                            <CheckCircle2 className="h-4 w-4" /> Approve finding
                          </Button>
                        </form>
                      ),
                    },
                    {
                      id: 'reject',
                      label: 'Reject',
                      content: (
                        <form onSubmit={rejectForm.handleSubmit(submitReject)} className="space-y-3" noValidate>
                          <Field label="Reason" htmlFor="reject-reason" error={rejectForm.formState.errors.reason?.message}>
                            <Textarea id="reject-reason" rows={3} {...rejectForm.register('reason')} />
                          </Field>
                          <Button type="submit" variant="danger" loading={reject.isPending}>
                            <XCircle className="h-4 w-4" /> Reject finding
                          </Button>
                        </form>
                      ),
                    },
                    {
                      id: 'edit',
                      label: 'Edit',
                      content: (
                        <form onSubmit={editForm.handleSubmit(submitEdit)} className="space-y-3" noValidate>
                          <div className="grid gap-3 sm:grid-cols-2">
                            <Field label="Severity" htmlFor="edit-severity" error={editForm.formState.errors.severity?.message}>
                              <Select id="edit-severity" {...editForm.register('severity')}>
                                <option value="CRITICAL">Critical</option><option value="HIGH">High</option>
                                <option value="MEDIUM">Medium</option><option value="LOW">Low</option>
                              </Select>
                            </Field>
                            <Field label="Due date" htmlFor="edit-due">
                              <Input id="edit-due" type="date" {...editForm.register('due_date')} />
                            </Field>
                          </div>
                          <Field label="Gap description" htmlFor="edit-gap" error={editForm.formState.errors.gap_description?.message}>
                            <Textarea id="edit-gap" rows={3} {...editForm.register('gap_description')} />
                          </Field>
                          <Field label="Reason" htmlFor="edit-reason" error={editForm.formState.errors.reason?.message}>
                            <Textarea id="edit-reason" rows={2} {...editForm.register('reason')} />
                          </Field>
                          <Button type="submit" loading={edit.isPending}><Save className="h-4 w-4" /> Save edit</Button>
                        </form>
                      ),
                    },
                    {
                      id: 'reanalysis',
                      label: 'Request reanalysis',
                      content: (
                        <form onSubmit={reanalysisForm.handleSubmit(submitReanalysis)} className="space-y-3" noValidate>
                          <Field label="Reason" htmlFor="reanalysis-reason" error={reanalysisForm.formState.errors.reason?.message}>
                            <Textarea id="reanalysis-reason" rows={3} {...reanalysisForm.register('reason')} />
                          </Field>
                          <Button type="submit" loading={reanalysis.isPending}>
                            <RotateCcw className="h-4 w-4" /> Request reanalysis
                          </Button>
                        </form>
                      ),
                    },
                  ]}
                />
                <div className="mt-4"><DisclaimerBanner>Never auto-approve findings. Every decision is recorded in the audit log.</DisclaimerBanner></div>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </AsyncContent>
  );
}
