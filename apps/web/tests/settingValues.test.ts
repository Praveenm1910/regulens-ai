import { describe, expect, it } from 'vitest';
import type { SettingEntry } from '@/types/api';
import {
  formatSettingValue,
  parseSettingInput,
  toSettingInput,
  validateSettingValue,
  valuesEqual,
} from '@/features/settings/lib/settingValues';
import { profileSchema, profileValuesFromUser, toProfileUpdate } from '@/features/settings/lib/profileSchema';

function entry(overrides: Partial<SettingEntry> = {}): SettingEntry {
  return {
    section: 'general',
    key: 'application_name',
    label: 'Application name',
    description: 'Displayed name',
    type: 'string',
    value: 'ReguLens AI',
    default_value: 'ReguLens AI',
    options: [],
    sensitive: false,
    masked: false,
    configured: true,
    requires_confirmation: false,
    resettable: true,
    version: 1,
    updated_at: null,
    updated_by: null,
    ...overrides,
  };
}

describe('setting value helpers', () => {
  it('parses typed controls and round-trips list values', () => {
    expect(parseSettingInput(entry({ type: 'number' }), '12.5')).toBe(12.5);
    expect(parseSettingInput(entry({ type: 'boolean' }), 'true')).toBe(true);
    expect(parseSettingInput(entry({ type: 'list' }), 'A\nB')).toEqual(['A', 'B']);
    expect(toSettingInput(entry({ type: 'list' }), ['A', 'B'])).toBe('A\nB');
    expect(valuesEqual(['A'], ['A'])).toBe(true);
    expect(valuesEqual(1, '1')).toBe(false);
  });

  it('enforces numeric bounds, formats and JSON before saving', () => {
    const numeric = entry({ type: 'integer', min: 1, max: 10 });
    expect(validateSettingValue(numeric, 11)).toMatch(/at most 10/);
    expect(validateSettingValue(numeric, 2.5)).toMatch(/whole number/);
    expect(validateSettingValue(numeric, 2)).toBeNull();

    const email = entry({ pattern: '^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$' });
    expect(validateSettingValue(email, 'not-an-email')).toMatch(/invalid format/);
    expect(validateSettingValue(entry({ type: 'json' }), '{oops')).toMatch(/valid JSON/);
    expect(formatSettingValue(['A', 'B'])).toBe('A, B');
    expect(formatSettingValue(true)).toBe('Enabled');
  });
});

describe('profile schema', () => {
  it('accepts a complete profile and converts blank optional fields to null', () => {
    const values = profileSchema.parse({
      name: 'Aarav Mehta',
      first_name: 'Aarav',
      last_name: '',
      email: 'aarav@example.com',
      phone: '+91 98765 43210',
      job_title: '',
      department: 'Compliance',
      organization: 'ReguLens',
      avatar_url: '',
      timezone: 'Asia/Kolkata',
      preferred_language: 'en-GB',
    });
    const payload = toProfileUpdate(values);
    expect(payload.last_name).toBeNull();
    expect(payload.email).toBe('aarav@example.com');
    expect(payload.timezone).toBe('Asia/Kolkata');
    expect(payload.preferred_language).toBe('en-GB');
  });

  it('rejects invalid phone, timezone and language values', () => {
    const base = {
      name: 'Test User',
      first_name: '',
      last_name: '',
      email: 'test@example.com',
      phone: '',
      job_title: '',
      department: '',
      organization: '',
      avatar_url: '',
      timezone: 'UTC',
      preferred_language: 'en',
    };
    expect(profileSchema.safeParse({ ...base, phone: 'not-a-phone' }).success).toBe(false);
    expect(profileSchema.safeParse({ ...base, timezone: 'Mars/Olympus' }).success).toBe(false);
    expect(profileSchema.safeParse({ ...base, preferred_language: 'en_US' }).success).toBe(false);
  });

  it('builds form defaults from an existing user', () => {
    const values = profileValuesFromUser({
      id: 1,
      name: 'Test User',
      first_name: null,
      last_name: null,
      email: 'test@example.com',
      phone: null,
      job_title: null,
      role: 'VIEWER',
      department: null,
      organization: null,
      avatar_url: null,
      timezone: 'UTC',
      preferred_language: 'en',
      is_active: true,
      created_at: new Date().toISOString(),
    });
    expect(values).toMatchObject({ name: 'Test User', phone: '', timezone: 'UTC' });
  });
});
