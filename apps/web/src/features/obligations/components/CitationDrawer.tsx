import { Drawer, DialogSection, KeyValue } from '@/components/ui/dialog';
import { AsyncContent } from '@/components/common/states';
import { TableSkeleton } from '@/components/ui/skeleton';
import { CitationCard } from '@/components/common/CitationCard';
import { StatusBadge } from '@/components/common/StatusBadge';
import { useObligation, useObligationCitation } from '../hooks/useObligations';

export function CitationDrawer({ id, onClose }: { id: number | null; onClose: () => void }) {
  const citationQuery = useObligationCitation(id);
  const obligationQuery = useObligation(id);

  return (
    <Drawer
      open={id != null}
      onClose={onClose}
      title="Citation & obligation evidence"
      description={obligationQuery.data?.document_title ?? undefined}
    >
      <AsyncContent
        isLoading={citationQuery.isLoading}
        isError={citationQuery.isError}
        error={citationQuery.error}
        onRetry={() => void citationQuery.refetch()}
        skeleton={<TableSkeleton rows={5} columns={2} />}
      >
        {obligationQuery.data && (
          <DialogSection title="Obligation">
            <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm dark:bg-slate-800/50">
              {obligationQuery.data.obligation_text}
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              <StatusBadge status={obligationQuery.data.review_status} kind="review" />
              <StatusBadge status={obligationQuery.data.citation_status} kind="citation" />
            </div>
          </DialogSection>
        )}
        <DialogSection title="Source citation">
          {citationQuery.data ? (
            <CitationCard citation={citationQuery.data} />
          ) : (
            <KeyValue label="Citation" value="Not available" />
          )}
        </DialogSection>
        {obligationQuery.data && (
          <DialogSection title="Metadata">
            <KeyValue label="Clause" value={obligationQuery.data.clause_number ?? '—'} />
            <KeyValue label="Responsible role" value={obligationQuery.data.responsible_role ?? '—'} />
            <KeyValue label="Explicit deadline" value={obligationQuery.data.explicit_deadline ?? '—'} />
            <KeyValue label="Deadline basis" value={obligationQuery.data.deadline_basis ?? '—'} />
            <KeyValue label="Type" value={obligationQuery.data.obligation_type ?? '—'} />
          </DialogSection>
        )}
      </AsyncContent>
    </Drawer>
  );
}
