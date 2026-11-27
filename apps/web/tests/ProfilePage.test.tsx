import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { User } from '@/types/api';
import { ProfilePage } from '@/features/settings/pages/ProfilePage';

const mocks = vi.hoisted(() => ({
  user: null as User | null,
  updateProfile: vi.fn(),
  changePassword: vi.fn(),
}));

vi.mock('@/features/settings/hooks/useProfile', () => ({
  useProfile: () => ({ data: mocks.user, isLoading: false, isError: false, error: null, refetch: vi.fn() }),
  useUpdateProfile: () => ({ mutateAsync: mocks.updateProfile, isPending: false }),
  useChangePassword: () => ({ mutateAsync: mocks.changePassword, isPending: false }),
  useNotifications: () => ({ data: [], isLoading: false, isError: false, error: null, refetch: vi.fn() }),
  useMarkNotificationRead: () => ({ mutateAsync: vi.fn(), isPending: false }),
}));

describe('ProfilePage', () => {
  beforeEach(() => {
    mocks.user = {
      id: 1,
      name: 'Aarav Mehta',
      first_name: 'Aarav',
      last_name: 'Mehta',
      email: 'officer@regulens.demo',
      phone: '+91 98765 43210',
      job_title: 'Compliance Officer',
      role: 'COMPLIANCE_OFFICER',
      department: 'Compliance',
      organization: 'ReguLens Demo',
      avatar_url: null,
      timezone: 'Asia/Kolkata',
      preferred_language: 'en-GB',
      is_active: true,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    mocks.updateProfile.mockReset().mockResolvedValue(mocks.user);
    mocks.changePassword.mockReset().mockResolvedValue({ message: 'Password updated successfully' });
  });

  it('renders persisted profile values from the API', () => {
    render(<ProfilePage />);
    expect(screen.getByLabelText('Full name')).toHaveValue('Aarav Mehta');
    expect(screen.getByLabelText('Phone')).toHaveValue('+91 98765 43210');
    expect(screen.getByLabelText('Timezone')).toHaveValue('Asia/Kolkata');
    expect(screen.getByLabelText('Preferred language')).toHaveValue('en-GB');
    expect(screen.getByTestId('profile-avatar-preview')).toHaveAttribute('title', 'Aarav Mehta');
  });

  it('saves valid profile edits and shows success feedback', async () => {
    const visitor = userEvent.setup();
    render(<ProfilePage />);

    await userEvent.clear(screen.getByLabelText('Full name'));
    await visitor.type(screen.getByLabelText('Full name'), 'Aarav Updated');
    await visitor.click(screen.getByRole('button', { name: /save profile/i }));

    await waitFor(() => expect(mocks.updateProfile).toHaveBeenCalledWith(
      expect.objectContaining({ name: 'Aarav Updated', email: 'officer@regulens.demo' }),
    ));
    expect(await screen.findByTestId('profile-success')).toHaveTextContent(/profile saved successfully/i);
  });

  it('rejects invalid profile input before saving', async () => {
    const visitor = userEvent.setup();
    render(<ProfilePage />);

    await visitor.clear(screen.getByLabelText('Email address'));
    await visitor.type(screen.getByLabelText('Email address'), 'invalid-email');
    await visitor.click(screen.getByRole('button', { name: /save profile/i }));

    expect(await screen.findByText(/enter a valid email address/i)).toBeInTheDocument();
    expect(mocks.updateProfile).not.toHaveBeenCalled();
  });

  it('discards edits when cancel is clicked', async () => {
    const visitor = userEvent.setup();
    render(<ProfilePage />);

    await visitor.clear(screen.getByLabelText('Full name'));
    await visitor.type(screen.getByLabelText('Full name'), 'Temporary Name');
    await visitor.click(screen.getByRole('button', { name: /^cancel$/i }));

    await waitFor(() => expect(screen.getByLabelText('Full name')).toHaveValue('Aarav Mehta'));
    expect(mocks.updateProfile).not.toHaveBeenCalled();
  });

  it('keeps password change in a separate form with confirmation validation', async () => {
    const visitor = userEvent.setup();
    render(<ProfilePage />);

    await visitor.type(screen.getByLabelText('Current password'), 'DemoPass123!');
    await visitor.type(screen.getByLabelText('New password'), 'AnotherDemoPass123!');
    await visitor.type(screen.getByLabelText('Confirm new password'), 'Different123!');
    await visitor.click(screen.getByRole('button', { name: /update password/i }));

    expect(await screen.findByText(/passwords do not match/i)).toBeInTheDocument();
    expect(mocks.changePassword).not.toHaveBeenCalled();

    await visitor.clear(screen.getByLabelText('Confirm new password'));
    await visitor.type(screen.getByLabelText('Confirm new password'), 'AnotherDemoPass123!');
    await visitor.click(screen.getByRole('button', { name: /update password/i }));

    await waitFor(() => expect(mocks.changePassword).toHaveBeenCalledWith({
      current_password: 'DemoPass123!',
      new_password: 'AnotherDemoPass123!',
    }));
  });
});
