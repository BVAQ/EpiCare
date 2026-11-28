import { expect, test } from '@playwright/test';

test('login page opens and placeholder sign-in reaches the home page', async ({ page }) => {
  await page.goto('/');
  // Unauthenticated users are redirected to the login page.
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole('heading', { name: 'Đăng nhập EpiCare' })).toBeVisible();

  await page.getByLabel('Tên hiển thị').fill('BS. Smoke Test');
  await page.getByLabel('Vai trò').selectOption('NURSE');
  await page.getByRole('button', { name: 'Đăng nhập' }).click();

  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('heading', { name: 'Xin chào, BS. Smoke Test' })).toBeVisible();
  await expect(page.getByTestId('current-role')).toHaveText('Điều dưỡng');
});
