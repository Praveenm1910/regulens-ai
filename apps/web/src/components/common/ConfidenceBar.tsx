import { cn } from '@/lib/utils';
import { formatScore } from '@/lib/utils';

export function ConfidenceBar({ value, label = 'Confidence' }: { value: number | null | undefined; label?: string }) {
  const score = typeof value === 'number' && Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
  const percent = Math.round(score * 100);
  const tone = score >= 0.85 ? 'bg-emerald-500' : score >= 0.65 ? 'bg-amber-500' : 'bg-red-500';

  return (
    <div className="w-full min-w-24" aria-label={`${label}: ${formatScore(value)}`}>
      <div className="mb-1 flex justify-between text-xs text-slate-500 dark:text-slate-400">
        <span>{label}</span>
        <span className="font-medium tabular-nums">{formatScore(value)}</span>
      </div>
      <div
        className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700"
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div className={cn('h-full rounded-full transition-all', tone)} style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}
