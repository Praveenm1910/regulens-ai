import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { SettingEntry, SettingsSection } from '@/types/api';
import { ConfigurationPanel } from '@/features/settings/components/ConfigurationPanel';

const mocks = vi.hoisted(() => ({
  sections: [] as SettingsSection[],
  validate: vi.fn(),
  update: vi.fn(),
  reset: vi.fn(),
}));

vi.mock('@/features/settings/hooks/useSettings', () => ({
  useAdminSettings: () => ({
    data: { sections: mocks.sections, generated_at: new Date().toISOString() },
    isLoading: false,
    isError: false,
    error: null,
    refetch: vi.fn(),
  }),
  useValidateSetting: () => ({ mutateAsync: mocks.validate, isPending: false }),
  useUpdateSetting: () => ({ mutateAsync: mocks.update, isPending: false }),
  useResetSetting: () => ({ mutateAsync: mocks.reset, isPending: false }),
}));

function setting(overrides: Partial<SettingEntry>): SettingEntry {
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

function section(id: string, label: string, entries: SettingEntry[]): SettingsSection {
  return { id, label, description: `${label} settings`, entries };
}

describe('ConfigurationPanel', () => {
  beforeEach(() => {
    mocks.sections = [];
    mocks.validate.mockReset().mockResolvedValue({ valid: true, normalized_value: true });
    mocks.update.mockReset().mockResolvedValue({});
    mocks.reset.mockReset().mockResolvedValue({});
  });

  it('saves a changed toggle through validation and the update API', async () => {
    mocks.sections = [
      section('sources', 'Regulatory Sources', [
        setting({
          section: 'sources',
          key: 'monitoring_enabled',
          label: 'Source monitoring',
          type: 'boolean',
          value: false,
          default_value: false,
        }),
      ]),
    ];
    const user = userEvent.setup();
    render(<ConfigurationPanel />);

    expect(screen.getByRole('button', { name: /save changes/i })).toBeDisabled();
    await user.click(screen.getByRole('switch', { name: 'Source monitoring' }));
    await user.click(screen.getByRole('button', { name: /save changes/i }));

    await waitFor(() => expect(mocks.validate).toHaveBeenCalledWith({
      section: 'sources',
      key: 'monitoring_enabled',
      value: true,
    }));
    await waitFor(() => expect(mocks.update).toHaveBeenCalledWith({
      section: 'sources',
      key: 'monitoring_enabled',
      payload: { value: true, reason: undefined },
    }));
    expect(await screen.findByTestId('settings-success')).toHaveTextContent(/saved 1 setting/i);
  });

  it('discards unsaved edits when cancel is clicked', async () => {
    mocks.sections = [
      section('general', 'General Settings', [setting({})]),
    ];
    const user = userEvent.setup();
    render(<ConfigurationPanel />);

    const input = screen.getByLabelText('Application name');
    await user.clear(input);
    await user.type(input, 'Unsaved name');
    expect(input).toHaveValue('Unsaved name');
    await user.click(screen.getByRole('button', { name: /^cancel$/i }));

    await waitFor(() => expect(screen.getByLabelText('Application name')).toHaveValue('ReguLens AI'));
    expect(mocks.update).not.toHaveBeenCalled();
  });

  it('blocks invalid numeric values before calling the update API', async () => {
    mocks.sections = [
      section('sources', 'Regulatory Sources', [
        setting({
          section: 'sources',
          key: 'max_upload_mb',
          label: 'Maximum upload size (MB)',
          type: 'number',
          value: 25,
          default_value: 25,
          min: 1,
          max: 200,
        }),
      ]),
    ];
    const user = userEvent.setup();
    render(<ConfigurationPanel />);

    const input = screen.getByLabelText('Maximum upload size (MB)');
    await user.clear(input);
    await user.type(input, '500');
    await user.click(screen.getByRole('button', { name: /save changes/i }));

    expect(await screen.findByText(/at most 200/i)).toBeInTheDocument();
    expect(mocks.update).not.toHaveBeenCalled();
  });

  it('requires confirmation for protected settings and records the reason', async () => {
    mocks.sections = [
      section('findings', 'Findings Configuration', [
        setting({
          section: 'findings',
          key: 'require_verified_citations',
          label: 'Require verified citations',
          type: 'boolean',
          value: true,
          default_value: true,
          requires_confirmation: true,
        }),
      ]),
    ];
    const user = userEvent.setup();
    render(<ConfigurationPanel />);

    await user.click(screen.getByRole('switch', { name: 'Require verified citations' }));
    await user.click(screen.getByRole('button', { name: /save changes/i }));
    expect(await screen.findByRole('dialog')).toHaveAttribute('aria-label', 'Save Findings Configuration');
    await user.type(screen.getByLabelText(/reason \(required\)/i), 'Approved by test');
    await user.click(screen.getByRole('button', { name: /confirm save/i }));

    await waitFor(() => expect(mocks.update).toHaveBeenCalledWith({
      section: 'findings',
      key: 'require_verified_citations',
      payload: { value: false, reason: 'Approved by test' },
    }));
  });

  it('resets a setting through a confirmation dialog', async () => {
    mocks.sections = [section('general', 'General Settings', [setting({})])];
    const user = userEvent.setup();
    render(<ConfigurationPanel />);

    await user.click(screen.getByTestId('reset-general.application_name'));
    expect(await screen.findByRole('dialog')).toHaveAttribute('aria-label', 'Reset setting');
    await user.click(screen.getByRole('button', { name: /reset setting/i }));

    await waitFor(() => expect(mocks.reset).toHaveBeenCalledWith({
      section: 'general',
      key: 'application_name',
      reason: 'Reset to default',
    }));
  });
});
