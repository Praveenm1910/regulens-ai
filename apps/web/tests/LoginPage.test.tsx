import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { LoginPage } from '@/features/settings/pages/LoginPage';
import { DEMO_EMAIL, DEMO_PASSWORD } from '@/lib/auth';

const loginMock = vi.fn();

vi.mock('@/lib/auth', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/lib/auth')>();
  return { ...actual, useAuth: () => ({ login: loginMock }) };
});

describe('LoginPage', () => {
  beforeEach(() => {
    loginMock.mockReset();
    loginMock.mockResolvedValue({ id: 1 });
  });

  it('validates email and password before submitting', async () => {
    const user = userEvent.setup();
    render(<LoginPage />);

    await user.type(screen.getByLabelText(/email address/i), 'not-an-email');
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    expect(await screen.findByText(/enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument();
    expect(loginMock).not.toHaveBeenCalled();
  });

  it('submits valid credentials and shows server errors', async () => {
    const user = userEvent.setup();
    render(<LoginPage />);

    await user.click(screen.getByRole('button', { name: /use demo credentials/i }));
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    await waitFor(() => expect(loginMock).toHaveBeenCalledWith(DEMO_EMAIL, DEMO_PASSWORD));
  });

  it('shows a rejected login message', async () => {
    const user = userEvent.setup();
    loginMock.mockRejectedValueOnce(new Error('Invalid credentials'));
    render(<LoginPage />);

    await user.click(screen.getByRole('button', { name: /use demo credentials/i }));
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid credentials');
  });
});
