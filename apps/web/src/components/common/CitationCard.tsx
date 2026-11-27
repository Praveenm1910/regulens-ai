import { ExternalLink, FileText, ShieldCheck, ShieldAlert } from 'lucide-react';
import type { Citation } from '@/types/api';
import { Badge } from '@/components/ui/badge';
import { StatusBadge } from './StatusBadge';


export function CitationCard({ citation }: { citation: Citation }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-4 dark:border-slate-700 dark:bg-slate-800/40">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        {citation.verified ? (
          <ShieldCheck className="h-4 w-4 text-emerald-600" aria-label="Citation verified" />
        ) : (
          <ShieldAlert className="h-4 w-4 text-amber-600" aria-label="Citation not verified" />
        )}
        <StatusBadge status={citation.verified ? 'VERIFIED' : 'UNVERIFIED'} kind="citation" />
        {citation.regulator && <Badge tone="blue">{citation.regulator}</Badge>}
        {citation.page_number != null && <Badge tone="slate">Page {citation.page_number}</Badge>}
      </div>
      <div className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-100">
        <FileText className="h-4 w-4 shrink-0 text-slate-400" />
        <span>{citation.document_title ?? 'Unknown document'}</span>
      </div>
      <div className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
        <span>Clause: {citation.clause_number ?? '—'}</span>
        <span>Circular: {citation.circular_number ?? '—'}</span>
      </div>
      {citation.exact_source_text && (
        <blockquote className="mt-3 border-l-2 border-brand-400 bg-white p-3 text-sm italic text-slate-700 dark:bg-slate-900 dark:text-slate-300">
          “{citation.exact_source_text}”
        </blockquote>
      )}
      {citation.source_url && (
        <a
          href={citation.source_url}
          target="_blank"
          rel="noreferrer"
          className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline dark:text-brand-400"
        >
          Open source document <ExternalLink className="h-3 w-3" />
        </a>
      )}
      {!citation.verified && (
        <p className="mt-3 text-xs text-amber-700 dark:text-amber-400">
          This citation has not been verified. Approval is disabled until a citation is verified.
        </p>
      )}
    </div>
  );
}
