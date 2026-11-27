import { useEffect, useState } from 'react';
import { ArrowDown, ArrowUp, Eye, Search } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input, Select } from '@/components/ui/input';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { TableWrapper } from '@/components/ui/dialog';
import { Pagination } from '@/components/tables/Pagination';
import { StatusBadge } from '@/components/common/StatusBadge';
import { ConfidenceBar } from '@/components/common/ConfidenceBar';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { formatDate } from '@/lib/utils';
import { useAuth } from '@/lib/auth';
import { useFindings } from '../hooks/useFindings';
import { FindingDetailDrawer } from '../components/FindingDetailDrawer';
import type { Finding } from '@/types/api';

export function FindingsPage() {
  const { isReviewer } = useAuth();
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [reviewStatus, setReviewStatus] = useState('');
  const [citationStatus, setCitationStatus] = useState('');
  const [regulator, setRegulator] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [selected, setSelected] = useState<Finding | null>(null);

  const filters = {
    page,
    page_size: pageSize,
    search,
    severity,
    review_status: reviewStatus,
    citation_status: citationStatus,
    regulator,
    sort_by: sortBy,
    sort_order: sortOrder,
  };
  const query = useFindings(filters);
  useEffect(() => setPage(1), [search, severity, reviewStatus, citationStatus, regulator, pageSize, sortBy, sortOrder]);

  const sort = (column: string) => {
    if (sortBy === column) setSortOrder((current) => (current === 'asc' ? 'desc' : 'asc'));
    else {
      setSortBy(column);
      setSortOrder('desc');
    }
  };

  const sortIcon = (column: string) =>
    sortBy === column ? (sortOrder === 'asc' ? <ArrowUp className="ml-1 inline h-3 w-3" /> : <ArrowDown className="ml-1 inline h-3 w-3" />) : null;

  return (
    <>
      <PageHeader
        title="Findings"
        description="AI-detected gaps between regulatory obligations and your policy/control baseline."
      />
      <div className="mb-4"><DisclaimerBanner>Findings are model-generated and require human review. Approval is blocked unless a source citation is verified.</DisclaimerBanner></div>
      <Card>
        <div className="filter-bar">
          <div className="w-full sm:w-64">
            <Field label="Search" htmlFor="finding-search">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <Input id="finding-search" className="pl-9" placeholder="Gap, obligation, policy…" value={search} onChange={(event) => setSearch(event.target.value)} />
              </div>
            </Field>
          </div>
          <div className="w-full sm:w-36">
            <Field label="Severity" htmlFor="finding-severity-filter">
              <Select id="finding-severity-filter" value={severity} onChange={(event) => setSeverity(event.target.value)}>
                <option value="">All</option>
                <option value="CRITICAL">Critical</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="Review status" htmlFor="finding-review-filter">
              <Select id="finding-review-filter" value={reviewStatus} onChange={(event) => setReviewStatus(event.target.value)}>
                <option value="">All</option>
                <option value="PENDING">Pending</option>
                <option value="APPROVED">Approved</option>
                <option value="REJECTED">Rejected</option>
                <option value="NEEDS_REANALYSIS">Needs reanalysis</option>
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-40">
            <Field label="Citation status" htmlFor="finding-citation-filter">
              <Select id="finding-citation-filter" value={citationStatus} onChange={(event) => setCitationStatus(event.target.value)}>
                <option value="">All</option>
                <option value="VERIFIED">Verified</option>
                <option value="CITATION_UNVERIFIED">Unverified</option>
              </Select>
            </Field>
          </div>
          <div className="w-full sm:w-36">
            <Field label="Regulator" htmlFor="finding-regulator-filter">
              <Input id="finding-regulator-filter" value={regulator} onChange={(event) => setRegulator(event.target.value)} placeholder="e.g. RBI" />
            </Field>
          </div>
        </div>

        <AsyncContent
          isLoading={query.isLoading}
          isError={query.isError}
          error={query.error}
          onRetry={() => void query.refetch()}
          isEmpty={query.data?.items.length === 0}
          emptyTitle="No findings found"
          emptyDescription="Run analysis on a regulation to generate findings, or adjust the filters."
        >
          <TableWrapper>
            <Table>
              <THead>
                <TR>
                  <TH><button type="button" onClick={() => sort('severity')}>Severity{sortIcon('severity')}</button></TH>
                  <TH>Gap</TH>
                  <TH>Source</TH>
                  <TH>Mapping</TH>
                  <TH><button type="button" onClick={() => sort('confidence_score')}>Confidence{sortIcon('confidence_score')}</button></TH>
                  <TH>Review</TH>
                  <TH>Citation</TH>
                  <TH>Due</TH>
                  <TH className="text-right">Actions</TH>
                </TR>
              </THead>
              <TBody>
                {query.data?.items.map((item) => (
                  <TR key={item.id}>
                    <TD><StatusBadge status={item.severity} kind="severity" /></TD>
                    <TD className="max-w-xs">
                      <p className="line-clamp-2 text-sm text-slate-800 dark:text-slate-100">{item.gap_description}</p>
                      <p className="mt-1 text-xs text-slate-500">{item.gap_type ?? `Finding #${item.id}`}</p>
                    </TD>
                    <TD className="max-w-40">
                      <p className="line-clamp-2 text-xs">{item.document_title ?? '—'}</p>
                      <p className="text-xs text-slate-500">{item.regulator ?? '—'} · {item.clause_number ?? '—'}</p>
                    </TD>
                    <TD className="max-w-40">
                      <p className="line-clamp-1 text-xs">{item.policy_name ?? 'No policy'}</p>
                      <p className="line-clamp-1 text-xs text-slate-500">{item.control_name ?? 'No control'}</p>
                      <StatusBadge status={item.mapping_status} kind="mapping" />
                    </TD>
                    <TD><ConfidenceBar value={item.confidence_score} /></TD>
                    <TD><StatusBadge status={item.review_status} kind="review" /></TD>
                    <TD><StatusBadge status={item.citation_status} kind="citation" /></TD>
                    <TD>{formatDate(item.due_date ?? item.target_due_date)}</TD>
                    <TD className="text-right">
                      {isReviewer ? (
                        <Button variant="ghost" size="icon" aria-label={`View finding ${item.id}`} onClick={() => setSelected(item)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                      ) : (
                        <span className="text-xs text-slate-400" title="Detail available to reviewers only">—</span>
                      )}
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
      <FindingDetailDrawer finding={selected} onClose={() => setSelected(null)} />
    </>
  );
}
