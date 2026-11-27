import { useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Field, Input, Select } from '@/components/ui/input';
import { StatusBadge } from '@/components/common/StatusBadge';
import { ConfidenceBar } from '@/components/common/ConfidenceBar';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { formatDateTime } from '@/lib/utils';
import { useAuth } from '@/lib/auth';
import { usePendingFindings } from '../hooks/useReview';
import { ReviewPanel } from '../components/ReviewPanel';

export function ReviewPage() {
  const { isReviewer } = useAuth();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [citationStatus, setCitationStatus] = useState('');
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const filters = { page, page_size: 20, search, severity, citation_status: citationStatus };
  const query = usePendingFindings(filters);
  useEffect(() => setPage(1), [search, severity, citationStatus]);

  const rows = query.data?.items ?? [];

  return (
    <>
      <PageHeader
        title="Review Queue"
        description="Pending findings awaiting a documented human decision. Approval requires a verified citation."
      />
      <div className="mb-4"><DisclaimerBanner>Approve only after checking the cited source. No finding is auto-approved.</DisclaimerBanner></div>

      <div className="grid gap-4 xl:grid-cols-[minmax(320px,0.8fr)_minmax(0,1.2fr)]">
        <Card className="h-fit">
          <CardHeader>
            <CardTitle>Pending findings</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <div className="filter-bar">
              <div className="w-full sm:w-full">
                <Field label="Search" htmlFor="review-search">
                  <div className="relative">
                    <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <Input id="review-search" className="pl-9" placeholder="Find a pending finding…" value={search} onChange={(event) => setSearch(event.target.value)} />
                  </div>
                </Field>
              </div>
              <div className="w-full sm:w-36">
                <Field label="Severity" htmlFor="review-severity">
                  <Select id="review-severity" value={severity} onChange={(event) => setSeverity(event.target.value)}>
                    <option value="">All</option>
                    <option value="CRITICAL">Critical</option><option value="HIGH">High</option>
                    <option value="MEDIUM">Medium</option><option value="LOW">Low</option>
                  </Select>
                </Field>
              </div>
              <div className="w-full sm:w-40">
                <Field label="Citation" htmlFor="review-citation">
                  <Select id="review-citation" value={citationStatus} onChange={(event) => setCitationStatus(event.target.value)}>
                    <option value="">All</option><option value="VERIFIED">Verified</option>
                    <option value="CITATION_UNVERIFIED">Unverified</option>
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
              emptyTitle="No pending findings"
              emptyDescription="Adjust filters or run analysis to create new findings."
            >
              <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                {rows.map((finding) => (
                  <li key={finding.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedId(finding.id)}
                      disabled={!isReviewer}
                      className={`w-full px-4 py-3 text-left transition-colors hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-70 dark:hover:bg-slate-800/50 ${selectedId === finding.id ? 'bg-brand-50 dark:bg-brand-950/40' : ''}`}
                      data-testid={`pending-finding-${finding.id}`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-brand-700 dark:text-brand-400">Finding #{finding.id}</span>
                        <StatusBadge status={finding.severity} kind="severity" />
                      </div>
                      <p className="mt-1 line-clamp-2 text-sm text-slate-700 dark:text-slate-200">{finding.gap_description ?? finding.obligation_text}</p>
                      <div className="mt-2 flex flex-wrap items-center gap-2">
                        <StatusBadge status={finding.citation_status} kind="citation" />
                        <span className="text-xs text-slate-400">{formatDateTime(finding.created_at)}</span>
                        <div className="ml-auto w-24"><ConfidenceBar value={finding.confidence_score} label="Conf." /></div>
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
              {rows.length > 0 && (
                <div className="flex items-center justify-between border-t border-slate-100 px-4 py-3 text-xs dark:border-slate-800">
                  <span className="text-slate-500">{query.data?.total ?? 0} pending findings</span>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>Previous</Button>
                    <Button variant="outline" size="sm" disabled={page >= (query.data?.pages ?? 1)} onClick={() => setPage((current) => current + 1)}>Next</Button>
                  </div>
                </div>
              )}
            </AsyncContent>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4 sm:p-6">
            {!isReviewer ? (
              <div className="flex min-h-64 flex-col items-center justify-center text-center" role="note">
                <p className="text-sm font-medium text-slate-700 dark:text-slate-200">Read-only access</p>
                <p className="mt-1 max-w-sm text-sm text-slate-500">
                  Finding detail and review actions are restricted to administrators and compliance officers. Your role
                  can view the pending queue but not individual records.
                </p>
              </div>
            ) : selectedId == null ? (
              <div className="flex min-h-64 flex-col items-center justify-center text-center">
                <p className="text-sm font-medium text-slate-700 dark:text-slate-200">Select a pending finding</p>
                <p className="mt-1 max-w-sm text-sm text-slate-500">Evidence, history, and review actions appear here.</p>
              </div>
            ) : (
              <ReviewPanel key={selectedId} findingId={selectedId} onDone={() => { setSelectedId(null); void query.refetch(); }} />
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
