import { useEffect, useState } from 'react';
import { Eye, Search } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input } from '@/components/ui/input';
import { Dialog, DialogSection, KeyValue, TableWrapper } from '@/components/ui/dialog';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { Pagination } from '@/components/tables/Pagination';
import { Badge } from '@/components/ui/badge';
import { AsyncContent } from '@/components/common/states';
import { formatDateTime, stringifyUnknown } from '@/lib/utils';
import { useAuditLog, useAuditLogs } from '../hooks/useAudit';
import type { AuditLog } from '@/types/api';

function AuditDetailDialog({ entry, onClose }: { entry: AuditLog | null; onClose: () => void }) {
  const query = useAuditLog(entry?.id ?? null);
  const data = query.data ?? entry;
  return (
    <Dialog open={entry != null} onClose={onClose} title={`Audit event #${entry?.id ?? ''}`} description={data?.action}>
      <AsyncContent isLoading={query.isLoading} isError={query.isError} error={query.error} onRetry={() => void query.refetch()}>
        {data && (
          <>
            <DialogSection title="Event">
              <KeyValue label="Timestamp" value={formatDateTime(data.timestamp)} />
              <KeyValue label="User" value={data.user_name ?? `User #${data.user_id ?? '—'}`} />
              <KeyValue label="Action" value={<Badge tone="blue">{data.action}</Badge>} />
              <KeyValue label="Entity" value={`${data.entity_type} #${data.entity_id ?? '—'}`} />
              <KeyValue label="Reason" value={data.reason ?? '—'} />
            </DialogSection>
            <DialogSection title="Previous value">
              <pre className="prose-document font-mono text-xs">{stringifyUnknown(data.previous_value)}</pre>
            </DialogSection>
            <DialogSection title="New value">
              <pre className="prose-document font-mono text-xs">{stringifyUnknown(data.new_value)}</pre>
            </DialogSection>
          </>
        )}
      </AsyncContent>
    </Dialog>
  );
}

export function AuditPage() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [entityType, setEntityType] = useState('');
  const [action, setAction] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [selected, setSelected] = useState<AuditLog | null>(null);

  const filters = { page, page_size: pageSize, search, entity_type: entityType, action, date_from: dateFrom, date_to: dateTo };
  const query = useAuditLogs(filters);
  useEffect(() => setPage(1), [search, entityType, action, dateFrom, dateTo, pageSize]);

  return (
    <>
      <PageHeader title="Audit Logs" description="Immutable record of decisions, edits, and system actions." />
      <Card>
        <div className="filter-bar">
          <div className="w-full sm:w-64">
            <Field label="Search" htmlFor="audit-search">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input id="audit-search" className="pl-9" placeholder="User, action, entity…" value={search} onChange={(event) => setSearch(event.target.value)} />
              </div>
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="Entity type" htmlFor="audit-entity">
              <Input id="audit-entity" value={entityType} onChange={(event) => setEntityType(event.target.value)} placeholder="e.g. finding" />
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="Action" htmlFor="audit-action">
              <Input id="audit-action" value={action} onChange={(event) => setAction(event.target.value)} placeholder="e.g. APPROVED" />
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="From" htmlFor="audit-from">
              <Input id="audit-from" type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} />
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="To" htmlFor="audit-to">
              <Input id="audit-to" type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} />
            </Field>
          </div>
        </div>
        <AsyncContent
          isLoading={query.isLoading}
          isError={query.isError}
          error={query.error}
          onRetry={() => void query.refetch()}
          isEmpty={query.data?.items.length === 0}
          emptyTitle="No audit events"
          emptyDescription="Actions recorded in the console will appear here."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR><TH>Timestamp</TH><TH>User</TH><TH>Action</TH><TH>Entity</TH><TH>Reason</TH><TH className="text-right">Actions</TH></TR>
              </THead>
              <TBody>
                {query.data?.items.map((item) => (
                  <TR key={item.id}>
                    <TD className="whitespace-nowrap text-xs">{formatDateTime(item.timestamp)}</TD>
                    <TD>{item.user_name ?? 'System'}</TD>
                    <TD><Badge tone="blue">{item.action}</Badge></TD>
                    <TD>{item.entity_type} #{item.entity_id ?? '—'}</TD>
                    <TD className="max-w-xs truncate text-xs">{item.reason ?? '—'}</TD>
                    <TD className="text-right">
                      <Button variant="ghost" size="icon" aria-label={`View audit event ${item.id}`} onClick={() => setSelected(item)}>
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
      <AuditDetailDialog entry={selected} onClose={() => setSelected(null)} />
    </>
  );
}
