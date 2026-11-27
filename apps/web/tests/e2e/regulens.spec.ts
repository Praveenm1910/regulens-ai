import { expect, test } from '@playwright/test';

const sections = [
  { label: 'Dashboard', path: '/', heading: 'Compliance Dashboard' },
  { label: 'Regulations', path: '/regulations', heading: 'Regulations' },
  { label: 'Obligations', path: '/obligations', heading: 'Obligations' },
  { label: 'Policies', path: '/policies', heading: 'Policies' },
  { label: 'Controls', path: '/controls', heading: 'Controls' },
  { label: 'Findings', path: '/findings', heading: 'Findings' },
  { label: 'Action Plans', path: '/action-plans', heading: 'Action Plans' },
  { label: 'Review Queue', path: '/review', heading: 'Review Queue' },
  { label: 'Audit Logs', path: '/audit', heading: 'Audit Logs' },
  { label: 'Settings', path: '/settings', heading: 'Settings' },
];

async function login(page: import('@playwright/test').Page) {
  await page.goto('/login');
  await page.getByRole('button', { name: /use demo credentials/i }).click();
  await page.getByRole('button', { name: /^sign in$/i }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('heading', { name: 'Compliance Dashboard' })).toBeVisible();
}

test.describe('ReguLens AI console', () => {
  test('logs in with demo credentials and renders dashboard KPIs', async ({ page }) => {
    await login(page);
    await expect(page.getByTestId('stat-documents')).toBeVisible();
    await expect(page.getByTestId('stat-obligations')).toBeVisible();
    await expect(page.getByTestId('stat-open-findings')).toBeVisible();
    await expect(page.getByTestId('stat-pending-approvals')).toBeVisible();
    await expect(page.getByText('Ask Copilot')).toBeVisible();
  });

  test('shows a clear error for invalid credentials', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel('Email address').fill('officer@regulens.demo');
    await page.getByRole('textbox', { name: 'Password' }).fill('NotTheRightPassword');
    await page.getByRole('button', { name: /^sign in$/i }).click();
    await expect(page.getByRole('alert')).toContainText(/invalid email or password/i);
    await expect(page).toHaveURL(/\/login$/);
  });

  test('navigates through all ten sections', async ({ page }) => {
    await login(page);
    for (const section of sections) {
      await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: section.label }).click();
      await expect(page).toHaveURL(new RegExp(`${section.path.replace('/', '\\/')}$`));
      await expect(page.getByRole('heading', { name: section.heading, exact: true })).toBeVisible();
    }
  });

  test('filters the review queue by citation verification status', async ({ page }) => {
    await login(page);
    await page.goto('/review');
    await page.getByLabel('Citation').selectOption('CITATION_UNVERIFIED');
    await expect(page.getByText('No pending findings')).toBeVisible();
  });

  test('approves a pending finding with a verified citation', async ({ page }) => {
    await login(page);
    await page.goto('/review');
    await page.getByLabel('Citation').selectOption('VERIFIED');
    const candidate = page.locator('[data-testid^="pending-finding-"]').first();
    await expect(candidate).toBeVisible();
    await expect(candidate.locator('[data-kind="citation"][data-status="VERIFIED"]')).toBeVisible();

    await candidate.click();
    const approveButton = page.getByTestId('approve-finding');
    await expect(approveButton).toBeEnabled();
    await approveButton.click();
    await expect(page.getByText(/approval recorded successfully/i)).toBeVisible();
  });
});
