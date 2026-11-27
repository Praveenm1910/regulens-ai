import { useEffect, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Eye, Search, Sparkles } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input, Select } from '@/components/ui/input';
import { Dialog } from '@/components/ui/dialog';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { TableWrapper } from '@/components/ui/dialog';
import { Pagination } from '@/components/tables/Pagination';
import { StatusBadge } from '@/components/common/StatusBadge';
import { AsyncContent } from '@/components/common/states';
import { formatDate, humanize } from '@/lib/utils';
import { useAuth } from '@/lib/auth';
import { useActionPlans, useGenerateActionPlans } from '../hooks/useActionPlans';
import { ActionPlanDetailDrawer } from '../components/ActionPlanDetailDrawer';
import type { ActionPlan } from '@/types/api';

const generateSchema = z.object({
  finding_ids: z.string().trim().optional(),
  document_id: z.union([z.coerce.number().int().positive(), z.literal('')]).optional(),
});
type GenerateValues = z.infer<typeof generateSchema>;

export function ActionPlansPage() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [priority, setPriority] = useState('');
  const [overdue, setOverdue] = useState('');
  const [selected, setSelected] = useState<ActionPlan | null>(null);
  const [generateOpen, setGenerateOpen] = useState(false);
  const { isReviewer } = useAuth();

  const filters = { page, page_size: pageSize, search, status, priority, overdue: overdue === 'true' ? true : undefined };
  const query = useActionPlans(filters);
  const generate = useGenerateActionPlans();
  useEffect(() => setPage(1), [search, status, priority, overdue, pageSize]);

  const form = useForm<GenerateValues>({
    resolver: zodResolver(generateSchema),
    defaultValues: { finding_ids: '', document_id: '' },
  });

  const submitGenerate = async (values: GenerateValues) => {
    const ids = values.finding_ids
      ?.split(/[\s,]+/)
      .map((value) => Number(value.trim()))
      .filter((value) => Number.isInteger(value) && value > 0);
    await generate.mutateAsync({
      finding_ids: ids && ids.length > 0 ? ids : undefined,
      document_id: values.document_id === '' || values.document_id == null ? undefined : Number(values.document_id),
    });
    form.reset();
    setGenerateOpen(false);
  };

  return (
    <>
      <PageHeader
        title="Action Plans"
        description="Remediation tasks drafted from approved findings and tracked to completion."
        actions={
          isReviewer ? (
            <Button size="sm" onClick={() => setGenerateOpen(true)}>
              <Sparkles className="h-3.5 w-3.5" /> Generate drafts
            </Button>
          ) : undefined
        }
      />
      <Card>
        <div className="filter-bar">
          <div className="w-full sm:w-64">
            <Field label="Search" htmlFor="plan-search">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input id="plan-search" className="pl-9" placeholder="Title, owner, task…" value={search} onChange={(event) => setSearch(event.target.value)} />
              </div>
            </Field>
          </div>
          <div className="w-full sm:w-44">
            <Field label="Status" htmlFor="plan-status-filter">
              <Select id="plan-status-filter" value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="">All statuses</option>
                {['DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'BLOCKED', 'CANCELLED'].map((option) => (
                  <option key={option} value={option}>{humanize(option)}</option>
                ))}
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-36">
            <Field label="Priority" htmlFor="plan-priority-filter">
              <Select id="plan-priority-filter" value={priority} onChange={(event) => setPriority(event.target.value)}>
                <option value="">All</option>
                <option value="CRITICAL">Critical</option><option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option><option value="LOW">Low</option>
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-32">
            <Field label="Due" htmlFor="plan-overdue-filter">
              <Select id="plan-overdue-filter" value={overdue} onChange={(event) => setOverdue(event.target.value)}>
                <option value="">All</option><option value="true">Overdue only</option>
              </Select>
            </Field>
          </div>
        </div>
        <AsyncContent
          isLoading={query.isLoading}
          isError={query.isError}
          error={query.error}
          onRetry={() => void query.refetch()}
          isEmpty={query.data?.items.length === 0}
          emptyTitle="No action plans found"
          emptyDescription="Generate drafts from findings to build the remediation backlog."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR><TH>Task</TH><TH>Finding</TH><TH>Owner</TH><TH>Priority</TH><TH>Due date</TH><TH>Status</TH><TH className="text-right">Actions</TH></TR>
              </THead>
              <TBody>
                {query.data?.items.map((item) => (
                  <TR key={item.id}>
                    <TD className="max-w-sm">
                      <p className="font-medium text-slate-900 dark:text-slate-100">{item.title}</p>
                      <p className="line-clamp-2 text-xs text-slate-500">{item.task_description ?? item.finding_gap ?? '—'}</p>
                    </TD>
                    <TD>{item.severity ? <StatusBadge status={item.severity} kind="severity" /> : '—'}<p className="mt-1 text-xs text-slate-500">#{item.finding_id}</p></TD>
                    <TD>{item.assigned_owner_name ?? 'Unassigned'}</TD>
                    <TD><StatusBadge status={item.priority} kind="priority" /></TD>
                    <TD>{formatDate(item.approved_due_date ?? item.suggested_due_date)}</TD>
                    <TD><StatusBadge status={item.status} kind="action" /></TD>
                    <TD className="text-right">
                      <Button variant="ghost" size="icon" aria-label={`View action plan ${item.id}`} onClick={() => setSelected(item)}>
                        <Eye className="h-4 w-4" />
                      </Button>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          </TableWrapper>
          <Pagination
            page={page}
            pages={query.data?.pages ?? 1}
            total={query.data?.total ?? 0}
            pageSize={pageSize}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
          />
        </AsyncContent>
      </Card>

      <ActionPlanDetailDrawer plan={selected} onClose={() => setSelected(null)} />
      <Dialog
        open={generateOpen}
        onClose={() => setGenerateOpen(false)}
        title="Generate action plan drafts"
        description="Leave both fields empty to generate drafts for all eligible findings."
        footer={
          <>
            <Button variant="outline" onClick={() => setGenerateOpen(false)}>Cancel</Button>
            <Button form="generate-plans-form" type="submit" loading={generate.isPending}>Generate drafts</Button>
          </>
        }
      >
        <form id="generate-plans-form" onSubmit={form.handleSubmit(submitGenerate)} className="space-y-4" noValidate>
          <Field label="Finding IDs" htmlFor="generate-findings" hint="Comma or whitespace separated, e.g. 3, 4, 5" error={form.formState.errors.finding_ids?.message}>
            <Input id="generate-findings" placeholder="Optional" {...form.register('finding_ids')} />
          </Field>
          <Field label="Document ID" htmlFor="generate-document" error={form.formState.errors.document_id?.message}>
            <Input id="generate-document" type="number" min={1} placeholder="Optional" {...form.register('document_id')} />
          </Field>
        </form>
      </Dialog>
    </>
  );
}
