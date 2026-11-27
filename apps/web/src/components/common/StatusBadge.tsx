import { Badge, type BadgeTone } from '@/components/ui/badge';
import { humanize } from '@/lib/utils';

export type BadgeKind =
  | 'review'
  | 'citation'
  | 'severity'
  | 'action'
  | 'processing'
  | 'mapping'
  | 'control'
  | 'priority'
  | 'general';

const toneMaps: Record<Exclude<BadgeKind, 'general'>, Record<string, BadgeTone>> = {
  review: {
    PENDING: 'amber',
    APPROVED: 'green',
    REJECTED: 'red',
    NEEDS_REANALYSIS: 'purple',
    EDITED: 'blue',
  },
  citation: {
    VERIFIED: 'green',
    CITATION_UNVERIFIED: 'amber',
    UNVERIFIED: 'amber',
    NOT_CHECKED: 'slate',
    FAILED: 'red',
  },
  severity: { CRITICAL: 'red', HIGH: 'amber', MEDIUM: 'blue', LOW: 'slate' },
  action: {
    COMPLETED: 'green',
    APPROVED: 'green',
    DRAFT: 'slate',
    IN_PROGRESS: 'blue',
    PENDING_APPROVAL: 'amber',
    BLOCKED: 'red',
    CANCELLED: 'slate',
    OVERDUE: 'red',
  },
  processing: { COMPLETED: 'green', FAILED: 'red', PROCESSING: 'blue', PENDING: 'amber', EXTRACTED: 'green' },
  mapping: { MAPPED: 'green', PARTIAL: 'amber', PARTIALLY_MAPPED: 'amber', UNMAPPED: 'red', NONE: 'slate' },
  control: {
    IMPLEMENTED: 'green',
    PARTIALLY_IMPLEMENTED: 'amber',
    NOT_IMPLEMENTED: 'red',
    PLANNED: 'blue',
    ACTIVE: 'green',
    DRAFT: 'slate',
  },
  priority: { CRITICAL: 'red', HIGH: 'amber', MEDIUM: 'blue', LOW: 'slate' },
};

export function StatusBadge({
  status,
  kind = 'general',
  label,
}: {
  status: string | null | undefined;
  kind?: BadgeKind;
  label?: string;
}) {
  const normalized = (status ?? '').toUpperCase();
  const tone =
    kind === 'general' ? ('neutral' as BadgeTone) : (toneMaps[kind][normalized] ?? ('neutral' as BadgeTone));
  return (
    <Badge tone={tone} data-status={normalized} data-kind={kind}>
      {label ?? humanize(status) ?? '—'}
    </Badge>
  );
}
