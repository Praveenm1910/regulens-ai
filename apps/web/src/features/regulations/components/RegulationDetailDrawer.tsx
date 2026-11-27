import { Drawer, DialogSection, KeyValue } from '@/components/ui/dialog';
import { Badge } from '@/components/ui/badge';
import { StatusBadge } from '@/components/common/StatusBadge';
import { AsyncContent } from '@/components/common/states';
import { TableSkeleton } from '@/components/ui/skeleton';
import { formatDate, stringifyUnknown } from '@/lib/utils';
import { useRegulation } from '../hooks/useRegulations';
import type { WorkflowResult } from '@/types/api';

export function RegulationDetailDrawer({
  id,
  onClose,
  workflow,
}: {
  id: number | null;
  onClose: () => void;
  workflow?: WorkflowResult | null;
}) {
  const query = useRegulation(id);
  const regulation = query.data?.regulation;
  const clauses = query.data?.clauses ?? [];

  return (
    <Drawer
      open={id != null}
      onClose={onClose}
      title={regulation?.document_title ?? 'Regulation detail'}
      description={regulation?.circular_number ?? undefined}
    >
      <AsyncContent
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        onRetry={() => void query.refetch()}
        skeleton={<TableSkeleton rows={6} columns={2} />}
      >
        {regulation && (
          <>
            <DialogSection title="Document">
              <KeyValue label="Regulator" value={regulation.regulator ?? '—'} />
              <KeyValue label="Document type" value={regulation.document_type ?? '—'} />
              <KeyValue label="Circular number" value={regulation.circular_number ?? '—'} />
              <KeyValue label="Publication date" value={formatDate(regulation.publication_date)} />
              <KeyValue label="Effective date" value={formatDate(regulation.effective_date)} />
              <KeyValue label="Processing status" value={<StatusBadge status={regulation.processing_status} kind="processing" />} />
              <KeyValue label="Clauses" value={regulation.clause_count} />
              {regulation.source_url && (
                <a href={regulation.source_url} target="_blank" rel="noreferrer" className="text-xs text-brand-600 hover:underline">
                  Source URL ↗
                </a>
              )}
              {regulation.extraction_error && (
                <p className="text-xs text-red-600 dark:text-red-400">Extraction error: {regulation.extraction_error}</p>
              )}
            </DialogSection>
            <DialogSection title={`Clauses (${clauses.length})`}>
              {clauses.length === 0 ? (
                <p className="text-sm text-slate-500">No clauses extracted yet.</p>
              ) : (
                <ol className="space-y-3">
                  {clauses.map((clause) => (
                    <li key={clause.id} className="rounded-md border border-slate-200 p-3 dark:border-slate-700">
                      <div className="mb-1 flex items-center gap-2">
                        <Badge tone="blue">{clause.clause_number ?? `Clause ${clause.id}`}</Badge>
                        {clause.page_number != null && <Badge tone="slate">Page {clause.page_number}</Badge>}
                      </div>
                      <p className="whitespace-pre-wrap text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                        {clause.clause_text}
                      </p>
                    </li>
                  ))}
                </ol>
              )}
            </DialogSection>
            {workflow && (
              <DialogSection title="Workflow result">
                <pre className="prose-document font-mono text-xs">{stringifyUnknown(workflow)}</pre>
              </DialogSection>
            )}
          </>
        )}
      </AsyncContent>
    </Drawer>
  );
}
