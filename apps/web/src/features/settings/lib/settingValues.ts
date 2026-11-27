import type { SettingEntry } from '@/types/api';

export const settingKey = (entry: Pick<SettingEntry, 'section' | 'key'>) => `${entry.section}.${entry.key}`;

export function parseSettingInput(entry: SettingEntry, raw: string): unknown {
  if (entry.type === 'boolean') return raw === 'true';
  if (entry.type === 'number' || entry.type === 'integer') {
    if (raw.trim() === '') return '';
    const parsed = Number(raw);
    return Number.isFinite(parsed) ? parsed : raw;
  }
  if (entry.type === 'list') {
    return raw
      .split('\n')
      .map((item) => item.trim())
      .filter(Boolean);
  }
  return raw;
}

export function toSettingInput(entry: SettingEntry, value: unknown): string {
  if (value == null) return '';
  if (entry.type === 'list' && Array.isArray(value)) return value.join('\n');
  if (entry.type === 'boolean') return value ? 'true' : 'false';
  return String(value);
}

export function valuesEqual(left: unknown, right: unknown): boolean {
  if (left === right) return true;
  try {
    return JSON.stringify(left) === JSON.stringify(right);
  } catch {
    return false;
  }
}

export function validateSettingValue(entry: SettingEntry, value: unknown): string | null {
  if (entry.sensitive) return null;
  switch (entry.type) {
    case 'boolean':
      return typeof value === 'boolean' ? null : 'Choose enabled or disabled.';
    case 'number':
    case 'integer': {
      if (typeof value !== 'number' || !Number.isFinite(value)) return 'Enter a valid number.';
      if (entry.type === 'integer' && !Number.isInteger(value)) return 'Enter a whole number.';
      if (entry.min != null && value < entry.min) return `Value must be at least ${entry.min}.`;
      if (entry.max != null && value > entry.max) return `Value must be at most ${entry.max}.`;
      return null;
    }
    case 'select': {
      const allowed = entry.options.map((option) => String(option.value));
      return allowed.includes(String(value)) ? null : 'Select one of the available options.';
    }
    case 'list': {
      if (!Array.isArray(value) || value.some((item) => typeof item !== 'string' || !item.trim())) {
        return 'Every entry must be a non-empty value.';
      }
      return null;
    }
    case 'string':
    case 'textarea':
    case 'json': {
      if (typeof value !== 'string' || !value.trim()) return 'A value is required.';
      if (entry.type === 'json') {
        try {
          JSON.parse(value);
        } catch {
          return 'Enter valid JSON.';
        }
      }
      if (entry.pattern) {
        try {
          if (!new RegExp(entry.pattern).test(value)) return 'The value has an invalid format.';
        } catch {
          return 'The configured format rule could not be validated.';
        }
      }
      return null;
    }
    default:
      return null;
  }
}

export function formatSettingValue(value: unknown): string {
  if (value == null || value === '') return '—';
  if (typeof value === 'boolean') return value ? 'Enabled' : 'Disabled';
  if (Array.isArray(value)) return value.join(', ') || '—';
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}
