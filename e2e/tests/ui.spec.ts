import { expect, test, type Page } from '@playwright/test';
import { API_URL } from '../playwright.config';

const shot = (page: Page, name: string) => page.screenshot({ path: `screenshots/${name}.png`, fullPage: true });

// Research flow: the dashboard shows live research responses served by the PHP API.
test.describe('Research flow', () => {
  test('dashboard renders live data from the PHP API over CORS', async ({ page }) => {
    const apiCalls: { url: string; status: number; cors: string | undefined }[] = [];
    page.on('response', (response) => {
      if (response.url().startsWith(`${API_URL}/api/`)) {
        apiCalls.push({ url: response.url(), status: response.status(), cors: response.headers()['access-control-allow-origin'] });
      }
    });

    await page.goto('/');
    await expect(page.getByTestId('api-status')).toContainText('PHP API online');
    await expect(page.getByTestId('result-row')).toHaveCount(18);
    await expect(page.getByTestId('experiment-count')).toHaveText('18');
    await expect(page.getByTestId('best-accuracy')).toContainText('%');
    await expect(page.getByText('Live from PHP API')).toBeVisible();
    await expect(page.getByText('Random Forest').first()).toBeVisible();

    // The browser really called the PHP service on another origin and CORS let the response through.
    expect(apiCalls.map((c) => new URL(c.url).pathname)).toEqual(expect.arrayContaining(['/api/health', '/api/summary', '/api/results']));
    for (const call of apiCalls) {
      expect(call.status).toBe(200);
      expect(call.cors).toBeTruthy();
    }
    await shot(page, '01-dashboard-live-php-data');
  });

  test('switching to the pre-departure setting loads different research numbers', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('result-row')).toHaveCount(18);
    const paperBest = await page.getByTestId('best-accuracy').innerText();

    const request = page.waitForResponse((r) => r.url().includes('/api/results?setting=pre_departure'));
    await page.getByTestId('setting-pre').click();
    expect((await request).status()).toBe(200);

    await expect(page.getByTestId('best-accuracy')).not.toHaveText(paperBest);
    await expect(page.getByTestId('result-row')).toHaveCount(18);
    await shot(page, '02-pre-departure-setting');
  });
});

// User flow: a visitor checks a flight; the PHP backend validates it and answers honestly.
test.describe('User flow', () => {
  test('invalid flight details are rejected by the API and explained', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('result-row')).toHaveCount(18);
    await page.getByTestId('f-origin').fill('');
    await page.getByTestId('f-submit').click();

    const result = page.getByTestId('prediction-result');
    await expect(result).toHaveAttribute('data-kind', 'invalid');
    await expect(result).toContainText('Missing required fields');
    await expect(result).toContainText('origin');
    await shot(page, '03-user-flow-validation-error');
  });

  test('a valid flight is answered "unavailable" instead of an invented prediction', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('result-row')).toHaveCount(18);
    await page.getByTestId('f-hour').fill('18');
    await page.getByTestId('f-distance').fill('1200');
    await page.getByTestId('f-carrier').fill('UA');
    await page.getByTestId('f-origin').fill('SFO');
    await page.getByTestId('f-destination').fill('SEA');

    const post = page.waitForResponse((r) => r.url().endsWith('/api/predict/staged') && r.request().method() === 'POST');
    await page.getByTestId('f-submit').click();
    expect((await post).status()).toBe(503);

    const result = page.getByTestId('prediction-result');
    await expect(result).toHaveAttribute('data-kind', 'unavailable');
    await expect(result).toContainText('Prediction unavailable');
    await expect(result).toContainText('stage1_delay_classifier.joblib');
    await shot(page, '04-user-flow-unavailable');
  });

  test('the page degrades gracefully when the backend is down', async ({ page }) => {
    await page.route(`${API_URL}/api/**`, (route) => route.abort('connectionrefused'));
    await page.goto('/');
    await expect(page.getByTestId('error-panel')).toContainText('Unable to connect to the PHP backend');
    await shot(page, '05-backend-down');
  });
});
