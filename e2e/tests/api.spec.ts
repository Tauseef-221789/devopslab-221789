import { expect, test } from '@playwright/test';
import { API_URL, FRONTEND_URL } from '../playwright.config';

// Research flow 1: the REST API serves the research results correctly.
test.describe('PHP REST API', () => {
  test('health reports a running PHP backend and its version', async ({ request }) => {
    const res = await request.get(`${API_URL}/api/health`);
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.status).toBe('success');
    expect(body.message).toBe('PHP backend is healthy');
    expect(body.php).toMatch(/^8\./);
    expect(body.version).toBeTruthy();
  });

  test('summary returns the 36 experiments of the research paper', async ({ request }) => {
    const body = await (await request.get(`${API_URL}/api/summary`)).json();
    expect(body.experiment_count).toBe(36);
    expect(body.paper_style_count).toBe(18);
    expect(body.pre_departure_count).toBe(18);
    expect(body.best_paper.Model).toBe('Random Forest');
    expect(body.best_paper.test_accuracy).toBeGreaterThan(body.best_pre_departure.test_accuracy);
  });

  for (const [setting, count] of [['paper_style', 18], ['pre_departure', 18]] as const) {
    test(`results for ${setting}`, async ({ request }) => {
      const body = await (await request.get(`${API_URL}/api/results?setting=${setting}`)).json();
      expect(body.count).toBe(count);
      expect(body.results).toHaveLength(count);
      expect(body.best.test_accuracy).toBe(Math.max(...body.results.map((r: { test_accuracy: number }) => r.test_accuracy)));
    });
  }

  test('model filter works and unknown filters are 404', async ({ request }) => {
    const ok = await request.get(`${API_URL}/api/results?setting=paper_style&model=svc`);
    expect(ok.status()).toBe(200);
    expect((await ok.json()).count).toBe(3);
    expect((await request.get(`${API_URL}/api/results?model=nope`)).status()).toBe(404);
    expect((await request.get(`${API_URL}/api/nope`)).status()).toBe(404);
  });

  test('prediction endpoint validates input and is honest when no model exists', async ({ request }) => {
    const valid = { scheduled_hour: 9, distance_miles: 500, carrier: 'DL', origin: 'ATL', destination: 'ORD' };
    const missing = await request.post(`${API_URL}/api/predict/staged`, { data: { carrier: 'DL' } });
    expect(missing.status()).toBe(400);
    expect((await missing.json()).missing_fields).toContain('origin');
    const badHour = await request.post(`${API_URL}/api/predict/staged`, { data: { ...valid, scheduled_hour: 30 } });
    expect(badHour.status()).toBe(400);
    const unavailable = await request.post(`${API_URL}/api/predict/staged`, { data: valid });
    expect(unavailable.status()).toBe(503);
    expect((await unavailable.json()).status).toBe('unavailable');
  });
});

// Integration: browsers only accept cross-origin answers when CORS allows the frontend origin.
test.describe('CORS integration', () => {
  test('the frontend origin is allowed', async ({ request }) => {
    const res = await request.get(`${API_URL}/api/health`, { headers: { Origin: FRONTEND_URL } });
    expect(res.headers()['access-control-allow-origin']).toBe(FRONTEND_URL);
    expect(res.headers()['vary']).toContain('Origin');
  });

  test('preflight for the JSON POST succeeds', async ({ request }) => {
    const res = await request.fetch(`${API_URL}/api/predict/staged`, {
      method: 'OPTIONS',
      headers: { Origin: FRONTEND_URL, 'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'content-type' },
    });
    expect(res.status()).toBe(204);
    expect(res.headers()['access-control-allow-origin']).toBe(FRONTEND_URL);
    expect(res.headers()['access-control-allow-methods']).toContain('POST');
    expect(res.headers()['access-control-allow-headers']).toContain('Content-Type');
  });

  test('an unknown origin gets no CORS headers', async ({ request }) => {
    const res = await request.get(`${API_URL}/api/health`, { headers: { Origin: 'http://evil.example' } });
    expect(res.status()).toBe(200);
    expect(res.headers()['access-control-allow-origin']).toBeUndefined();
  });

  test('the nginx same-origin /api proxy reaches the same PHP backend', async ({ request }) => {
    const direct = await (await request.get(`${API_URL}/api/health`)).json();
    const proxied = await (await request.get(`${FRONTEND_URL}/api/health`)).json();
    expect(proxied.version).toBe(direct.version);
    expect(proxied.php).toBe(direct.php);
  });
});
