import { expect, test, type Page } from '@playwright/test';

const API = 'http://127.0.0.1:8000/api/v1';
const DEMO_PASSWORD = 'DemoPass123!';
const ADMIN_EMAIL = 'admin@regulens.demo';
const OFFICER_EMAIL = 'officer@regulens.demo';

type Headers = Record<string, string>;

async function login(page: Page, email: string): Promise<void> {
  await page.goto('/login');
  await page.getByLabel('Email address').fill(email);
  await page.locator('#password').fill(DEMO_PASSWORD);
  await page.getByRole('button', { name: /^sign in$/i }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('heading', { name: 'Compliance Dashboard' })).toBeVisible();
}

async function authHeaders(page: Page): Promise<Headers> {
  const token = await page.evaluate(() => window.localStorage.getItem('regulens_token'));
  expect(token).toBeTruthy();
  return { Authorization: `Bearer ${token}` };
}

function profilePayload(user: Record<string, unknown>): Record<string, unknown> {
  return {
    name: user.name,
    first_name: user.first_name ?? null,
    last_name: user.last_name ?? null,
    email: user.email,
    phone: user.phone ?? null,
    job_title: user.job_title ?? null,
    department: user.department ?? null,
    organization: user.organization ?? null,
    avatar_url: user.avatar_url ?? null,
    timezone: user.timezone || 'UTC',
    preferred_language: user.preferred_language || 'en',
  };
}

test.describe('configuration and profile settings', () => {
  test('admin saves, cancels, resets and audits a setting', async ({ page }) => {
    let headers: Headers | null = null;
    try {
      await login(page, ADMIN_EMAIL);
      headers = await authHeaders(page);
      await page.goto('/settings');

      const navigation = page.getByRole('navigation', { name: 'Configuration sections' });
      await navigation.getByRole('button', { name: /General Settings/ }).click();
      const input = page.getByLabel('Application name');
      await expect(input).toBeVisible();
      const original = await input.inputValue();

      await input.fill('ReguLens E2E Console');
      await page.getByRole('button', { name: /save changes/i }).click();
      await expect(page.getByTestId('settings-success')).toContainText(/saved 1 setting/i);

      await page.reload();
      await expect(page.getByLabel('Application name')).toHaveValue('ReguLens E2E Console');

      await page.getByLabel('Application name').fill('Should not persist');
      await page.getByRole('button', { name: /^cancel$/i }).click();
      await expect(page.getByLabel('Application name')).toHaveValue('ReguLens E2E Console');

      await page.getByTestId('reset-general.application_name').click();
      await expect(page.getByRole('dialog', { name: 'Reset setting' })).toBeVisible();
      await page.getByRole('button', { name: /^reset setting$/i }).click();
      await expect(page.getByTestId('settings-success')).toContainText(/reset to its default/i);
      await expect(page.getByLabel('Application name')).toHaveValue(original);

      await page.reload();
      await expect(page.getByLabel('Application name')).toHaveValue(original);

      await page.getByRole('tab', { name: 'Change history' }).click();
      await expect(page.getByRole('cell', { name: 'general.application_name' }).first()).toBeVisible();
    } finally {
      if (headers) {
        await page.request.post(`${API}/admin/settings/general/application_name/reset`, {
          headers,
          data: { reason: 'E2E cleanup' },
        });
      }
    }
  });

  test('non-admin users cannot open or call administrative configuration', async ({ page }) => {
    await login(page, OFFICER_EMAIL);
    await page.goto('/settings');

    await expect(page.getByTestId('admin-access-required')).toBeVisible();
    await expect(page.getByRole('navigation', { name: 'Configuration sections' })).toHaveCount(0);

    const headers = await authHeaders(page);
    const settings = await page.request.get(`${API}/admin/settings`, { headers });
    expect(settings.status()).toBe(403);
    const versions = await page.request.get(`${API}/admin/settings/versions`, { headers });
    expect(versions.status()).toBe(403);
    const update = await page.request.put(`${API}/admin/settings/general/application_name`, {
      headers,
      data: { value: 'Unauthorized change' },
    });
    expect(update.status()).toBe(403);
  });

  test('profile changes persist and refresh the shell without exposing password workflows', async ({ page }) => {
    let headers: Headers | null = null;
    let original: Record<string, unknown> | null = null;
    try {
      await login(page, OFFICER_EMAIL);
      headers = await authHeaders(page);
      const me = await page.request.get(`${API}/auth/me`, { headers });
      expect(me.status()).toBe(200);
      const snapshot: Record<string, unknown> = await me.json();
      original = snapshot;

      await page.goto('/profile');
      const fullName = page.getByLabel('Full name');
      await expect(fullName).toHaveValue(String(snapshot.name));
      await fullName.fill('E2E Officer');
      await page.getByLabel('Timezone').selectOption('America/New_York');
      await page.getByRole('button', { name: /save profile/i }).click();

      await expect(page.getByTestId('profile-success')).toContainText(/profile saved successfully/i);
      await expect(page.getByTestId('header-user-name')).toHaveText('E2E Officer');
      await expect(page.getByTestId('sidebar-user-name')).toHaveText('E2E Officer');

      await page.reload();
      await expect(page.getByLabel('Full name')).toHaveValue('E2E Officer');
      await expect(page.getByLabel('Timezone')).toHaveValue('America/New_York');

      await page.getByLabel('Email address').fill('not-an-email');
      await page.getByRole('button', { name: /save profile/i }).click();
      await expect(page.getByText(/enter a valid email address/i)).toBeVisible();

      await page.locator('#current-password').fill(DEMO_PASSWORD);
      await page.locator('#new-password').fill('Mismatch123!');
      await page.locator('#confirm-password').fill('Different123!');
      await page.getByRole('button', { name: /update password/i }).click();
      await expect(page.getByText(/passwords do not match/i)).toBeVisible();
    } finally {
      if (headers && original) {
        await page.request.patch(`${API}/profile/me`, {
          headers,
          data: profilePayload(original),
        });
      }
    }
  });
});
