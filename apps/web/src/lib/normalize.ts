import { asRecord, humanize } from './utils';
import type { NamedCount, RegulatorSummary } from '../types/api';

const LABEL_KEYS = ['label', 'name', 'severity', 'status', 'category', 'key', 'type'];
const COUNT_KEYS = ['count', 'value', 'total', 'amount'];

function pick(record: Record<string, unknown>, keys: string[]): unknown {
  for (const key of keys) {
    if (record[key] !== undefined && record[key] !== null) return record[key];
  }
  return undefined;
}

function toCount(value: unknown): number {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value === 'string' && /^-?\d+(\.\d+)?$/.test(value.trim())) return Number(value);
  return 0;
}

/** Backend chart endpoints return list items shaped differently; normalize defensively. */
export function toNamedCounts(value: unknown): NamedCount[] {
  if (Array.isArray(value)) {
    return value.map((item, index) => {
      const record = asRecord(item);
      if (!record) return { label: `Item ${index + 1}`, count: 0 };
      const rawLabel = pick(record, LABEL_KEYS);
      return {
        label: typeof rawLabel === 'string' ? humanize(rawLabel) : `Item ${index + 1}`,
        count: toCount(pick(record, COUNT_KEYS)),
      };
    });
  }
  const record = asRecord(value);
  if (!record) return [];
  return Object.entries(record).map(([label, count]) => ({ label: humanize(label), count: toCount(count) }));
}

export function toRegulatorSummaries(value: unknown): RegulatorSummary[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item, index) => {
    const record = asRecord(item);
    if (!record) return [];
    const regulator = pick(record, ['regulator', 'name', 'label', 'authority']);
    return [
      {
        regulator: typeof regulator === 'string' ? regulator : `Regulator ${index + 1}`,
        documents: toCount(pick(record, ['documents', 'document_count', 'total_documents'])),
        obligations: toCount(pick(record, ['obligations', 'obligation_count', 'total_obligations'])),
        findings: toCount(pick(record, ['findings', 'finding_count', 'total_findings'])),
      },
    ];
  });
}
