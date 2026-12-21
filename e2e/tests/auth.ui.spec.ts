import { expect, test, type Page } from '@playwright/test';

const shot = (page: Page, name: string) => page.screenshot({ path: `screenshots/${name}.png`, fullPage: true });
const unique = () => `ui-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.test`;

// User flow in the browser: create an account, see the signed-in state with the results, sign out, sign in again.
test.describe('Account flow', () => {
  test('register, view results while signed in, sign out and sign in again', async ({ page }) => {
    const email = unique();
    await page.goto('/');
    await expect(page.getByTestId('auth-panel')).toBeVisible();

    await page.getByTestId('auth-mode-register').click();
    await page.getByTestId('auth-name').fill('Browser User');
    await page.getByTestId('auth-email').fill(email);
    await page.getByTestId('auth-password').fill('secret-pass-1');
    await page.getByTestId('auth-submit').click();
    await expect(page.getByTestId('auth-user')).toContainText('Browser User');
    await expect(page.getByTestId('auth-user')).toContainText(email);
    await expect(page.getByTestId('result-row')).toHaveCount(18);
    await shot(page, '06-signed-in-results');

    // The session survives a reload (token restored through /api/auth/me).
    await page.reload();
    await expect(page.getByTestId('auth-user')).toContainText('Browser User');

    await page.getByTestId('auth-logout').click();
    await expect(page.getByTestId('auth-user')).toHaveCount(0);

    await page.getByTestId('auth-mode-login').click();
    await page.getByTestId('auth-email').fill(email);
    await page.getByTestId('auth-password').fill('wrong-password');
    await page.getByTestId('auth-submit').click();
    await expect(page.getByTestId('auth-error')).toContainText('Invalid email or password');

    await page.getByTestId('auth-password').fill('secret-pass-1');
    await page.getByTestId('auth-submit').click();
    await expect(page.getByTestId('auth-user')).toContainText(email);
    await shot(page, '07-signed-in-again');
  });
});
