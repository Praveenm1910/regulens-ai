import { useEffect, useState } from 'react';
import { BookOpenCheck, Search } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input, Select } from '@/components/ui/input';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { TableWrapper } from '@/components/ui/dialog';
import { Pagination } from '@/components/tables/Pagination';
import { StatusBadge } from '@/components/common/StatusBadge';
import { ConfidenceBar } from '@/components/common/ConfidenceBar';
import { AsyncContent } from '@/components/common/states';
import { formatDate } from '@/lib/utils';
import { useObligations } from '../hooks/useObligations';
import { CitationDrawer } from '../components/CitationDrawer';

export function ObligationsPage() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [regulator, setRegulator] = useState('');
  const [type, setType] = useState('');
  const [reviewStatus, setReviewStatus] = useState('');
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const filters = { page, page_size: pageSize, search, regulator, obligation_type: type, review_status: reviewStatus };
  const query = useObligations(filters);
  useEffect(() => setPage(1), [search, regulator, type, reviewStatus, pageSize]);

  return (
    <>
      <PageHeader
        title="Obligations"
        description="Extracted, citeable requirements with confidence and review status."
      />
      <Card>
        <div className="filter-bar">
          <div className="w-full sm:w-72">
            <Field label="Search" htmlFor="obligation-search">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input id="obligation-search" className="pl-9" placeholder="Obligation text…" value={search} onChange={(event) => setSearch(event.target.value)} />
              </div>
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="Regulator" htmlFor="obligation-regulator">
              <Input id="obligation-regulator" value={regulator} onChange={(event) => setRegulator(event.target.value)} placeholder="e.g. RBI" />
            </Field>
          </div>
          <div className="w-full sm:w-44">
            <Field label="Obligation type" htmlFor="obligation-type">
              <Select id="obligation-type" value={type} onChange={(event) => setType(event.target.value)}>
                <option value="">All types</option>
                <option value="REPORTING">Reporting</option>
                <option value="DISCLOSURE">Disclosure</option>
                <option value="RECORD_KEEPING">Record keeping</option>
                <option value="CAPITAL">Capital</option>
                <option value="OPERATIONAL">Operational</option>
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="Review status" htmlFor="obligation-review">
              <Select id="obligation-review" value={reviewStatus} onChange={(event) => setReviewStatus(event.target.value)}>
                <option value="">All statuses</option>
                <option value="PENDING">Pending</option>
                <option value="APPROVED">Approved</option>
                <option value="REJECTED">Rejected</option>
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
          emptyTitle="No obligations found"
          emptyDescription="Extract obligations from a regulation to populate this view."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR>
                  <TH>Obligation</TH>
                  <TH>Source</TH>
                  <TH>Responsible role</TH>
                  <TH>Deadline</TH>
                  <TH>Confidence</TH>
                  <TH>Review</TH>
                  <TH>Citation</TH>
                  <TH className="text-right">Evidence</TH>
                </TR>
              </THead>
              <TBody>
                {query.data?.items.map((item) => (
                  <TR key={item.id}>
                    <TD className="max-w-sm">
                      <p className="line-clamp-3 text-sm text-slate-800 dark:text-slate-100">{item.obligation_text}</p>
                      <p className="mt-1 text-xs text-slate-500">{item.clause_number ?? `Clause #${item.clause_id}`}</p>
                    </TD>
                    <TD className="max-w-40">
                      <p className="line-clamp-2 text-xs">{item.document_title ?? '—'}</p>
                      <p className="text-xs text-slate-500">{item.regulator ?? '—'}</p>
                    </TD>
                    <TD>{item.responsible_role ?? '—'}</TD>
                    <TD>{formatDate(item.explicit_deadline)}</TD>
                    <TD><ConfidenceBar value={item.confidence_score} /></TD>
                    <TD><StatusBadge status={item.review_status} kind="review" /></TD>
                    <TD><StatusBadge status={item.citation_status} kind="citation" /></TD>
                    <TD className="text-right">
                      <Button variant="ghost" size="icon" title="View citation" aria-label={`View citation for obligation ${item.id}`} onClick={() => setSelectedId(item.id)}>
                        <BookOpenCheck className="h-4 w-4" />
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
      <CitationDrawer id={selectedId} onClose={() => setSelectedId(null)} />
    </>
  );
}
