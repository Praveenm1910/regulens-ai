import { useEffect, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Eye, Link2, Search, Sparkles, UploadCloud, WandSparkles } from 'lucide-react';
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
import { formatDate } from '@/lib/utils';
import type { WorkflowResult } from '@/types/api';
import {
  useAddRegulationUrl,
  useAnalyzeRegulation,
  useExtractObligations,
  useRegulations,
} from '../hooks/useRegulations';
import { UploadDialog } from '../components/UploadDialog';
import { RegulationDetailDrawer } from '../components/RegulationDetailDrawer';

const urlSchema = z.object({ url: z.string().trim().url('Enter a valid URL'), regulator: z.string().trim().optional() });
type UrlValues = z.infer<typeof urlSchema>;

export function RegulationsPage() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [regulator, setRegulator] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [urlOpen, setUrlOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [workflow, setWorkflow] = useState<WorkflowResult | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const filters = { page, page_size: pageSize, search, regulator, sort_by: sortBy, sort_order: sortOrder };
  const query = useRegulations(filters);
  const extract = useExtractObligations();
  const analyze = useAnalyzeRegulation();
  const addUrl = useAddRegulationUrl();

  useEffect(() => setPage(1), [search, regulator, pageSize, sortBy, sortOrder]);

  const urlForm = useForm<UrlValues>({
    resolver: zodResolver(urlSchema),
    defaultValues: { url: '', regulator: '' },
  });

  const runExtract = async (id: number) => {
    setBusyId(id);
    try {
      await extract.mutateAsync(id);
    } finally {
      setBusyId(null);
    }
  };

  const runAnalyze = async (id: number) => {
    setBusyId(id);
    try {
      const result = await analyze.mutateAsync({ id, payload: { create_actions: false } });
      setWorkflow(result);
      setSelectedId(id);
    } finally {
      setBusyId(null);
    }
  };

  const submitUrl = async (values: UrlValues) => {
    await addUrl.mutateAsync({ url: values.url, regulator: values.regulator });
    urlForm.reset();
    setUrlOpen(false);
  };

  const rows = query.data?.items ?? [];

  return (
    <>
      <PageHeader
        title="Regulations"
        description="Ingest regulator publications, review extracted clauses, and trigger downstream analysis."
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => setUrlOpen(true)}>
              <Link2 className="h-3.5 w-3.5" /> Add URL
            </Button>
            <Button size="sm" onClick={() => setUploadOpen(true)}>
              <UploadCloud className="h-3.5 w-3.5" /> Upload document
            </Button>
          </>
        }
      />

      <Card>
        <div className="filter-bar">
          <div className="w-full sm:w-72">
            <Field label="Search" htmlFor="regulation-search">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input
                  id="regulation-search"
                  className="pl-9"
                  placeholder="Title, circular, regulator…"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
              </div>
            </Field>
          </div>
          <div className="w-full sm:w-44">
            <Field label="Regulator" htmlFor="regulation-filter">
              <Input
                id="regulation-filter"
                placeholder="e.g. RBI"
                value={regulator}
                onChange={(event) => setRegulator(event.target.value)}
              />
            </Field>
          </div>
          <div className="w-full sm:w-44">
            <Field label="Sort by" htmlFor="regulation-sort">
              <Select id="regulation-sort" value={sortBy} onChange={(event) => setSortBy(event.target.value)}>
                <option value="created_at">Created</option>
                <option value="document_title">Title</option>
                <option value="publication_date">Publication date</option>
                <option value="regulator">Regulator</option>
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-32">
            <Field label="Order" htmlFor="regulation-order">
              <Select
                id="regulation-order"
                value={sortOrder}
                onChange={(event) => setSortOrder(event.target.value as 'asc' | 'desc')}
              >
                <option value="desc">Descending</option>
                <option value="asc">Ascending</option>
              </Select>
            </Field>
          </div>
        </div>

        <AsyncContent
          isLoading={query.isLoading}
          isError={query.isError}
          error={query.error}
          onRetry={() => void query.refetch()}
          isEmpty={rows.length === 0}
          emptyTitle=" No regulations found"
          emptyDescription="Upload a document or add a URL to begin."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR>
                  <TH>Document</TH>
                  <TH>Regulator</TH>
                  <TH>Type</TH>
                  <TH>Published</TH>
                  <TH>Clauses</TH>
                  <TH>Status</TH>
                  <TH className="text-right">Actions</TH>
                </TR>
              </THead>
              <TBody>
                {rows.map((item) => (
                  <TR key={item.id}>
                    <TD className="max-w-xs">
                      <p className="font-medium text-slate-900 dark:text-slate-100">{item.document_title}</p>
                      <p className="text-xs text-slate-500">{item.circular_number ?? `ID #${item.id}`}</p>
                    </TD>
                    <TD>{item.regulator ?? '—'}</TD>
                    <TD>{item.document_type ?? '—'}</TD>
                    <TD>{formatDate(item.publication_date)}</TD>
                    <TD className="tabular-nums">{item.clause_count}</TD>
                    <TD><StatusBadge status={item.processing_status} kind="processing" /></TD>
                    <TD>
                      <div className="flex justify-end gap-1">
                        <Button variant="ghost" size="icon" title="View clauses" aria-label={`View clauses for ${item.document_title}`} onClick={() => { setWorkflow(null); setSelectedId(item.id); }}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          title="Extract obligations"
                          aria-label={`Extract obligations from ${item.document_title}`}
                          loading={busyId === item.id}
                          onClick={() => void runExtract(item.id)}
                        >
                          <WandSparkles className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          title="Run analysis"
                          aria-label={`Analyze ${item.document_title}`}
                          onClick={() => void runAnalyze(item.id)}
                        >
                          <Sparkles className="h-4 w-4" />
                        </Button>
                      </div>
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

      <UploadDialog open={uploadOpen} onClose={() => setUploadOpen(false)} />
      <RegulationDetailDrawer id={selectedId} onClose={() => setSelectedId(null)} workflow={workflow} />
      <Dialog
        open={urlOpen}
        onClose={() => setUrlOpen(false)}
        title="Add regulation URL"
        description="The backend will download and process the document."
        footer={
          <>
            <Button variant="outline" onClick={() => setUrlOpen(false)}>Cancel</Button>
            <Button form="add-url-form" type="submit" loading={addUrl.isPending}>Queue URL</Button>
          </>
        }
      >
        <form id="add-url-form" onSubmit={urlForm.handleSubmit(submitUrl)} className="space-y-4" noValidate>
          <Field label="Document URL" htmlFor="source-url" error={urlForm.formState.errors.url?.message}>
            <Input id="source-url" type="url" placeholder="https://…" {...urlForm.register('url')} />
          </Field>
          <Field label="Regulator (optional)" htmlFor="url-regulator">
            <Input id="url-regulator" {...urlForm.register('regulator')} />
          </Field>
        </form>
      </Dialog>
    </>
  );
}
