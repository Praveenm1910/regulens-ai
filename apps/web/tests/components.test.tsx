import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { StatusBadge } from '@/components/common/StatusBadge';
import { ConfidenceBar } from '@/components/common/ConfidenceBar';
import { friendlyErrorMessage } from '@/components/common/states';
import { ApiError } from '@/lib/api';

describe('StatusBadge', () => {
  it('renders a humanized status with its tone', () => {
    render(<StatusBadge status="NEEDS_REANALYSIS" kind="review" />);
    const badge = screen.getByText(/needs reanalysis/i);
    expect(badge).toBeInTheDocument();
    expect(badge).toHaveAttribute('data-status', 'NEEDS_REANALYSIS');
  });

  it('handles null statuses', () => {
    render(<StatusBadge status={null} />);
    expect(screen.getByText('—')).toBeInTheDocument();
  });
});

describe('ConfidenceBar', () => {
  it('renders a percentage and accessible progress value', () => {
    render(<ConfidenceBar value={0.876} />);
    expect(screen.getByText('88%')).toBeInTheDocument();
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '88');
  });

  it('renders a neutral value when confidence is missing', () => {
    render(<ConfidenceBar value={null} />);
    expect(screen.getByText('—')).toBeInTheDocument();
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '0');
  });
});

describe('friendlyErrorMessage', () => {
  it('explains 403 detail-access errors without showing a broken page', () => {
    const message = friendlyErrorMessage(new ApiError(403, 'Forbidden'));
    expect(message).toMatch(/do not have permission/i);
    expect(message).toMatch(/compliance officer/i);
  });
});
