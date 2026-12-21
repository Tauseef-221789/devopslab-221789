import { expect, test } from '@playwright/test';
import { API_URL } from '../playwright.config';

// User flow: register, log in, read the signed-in user, log out (PHP API, JSON over HTTP).
const unique = () => `e2e-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.test`;

test.describe('Accounts API', () => {
  test('register, log in, me and log out', async ({ request }) => {
    const email = unique();
    const reg = await request.post(`${API_URL}/api/auth/register`, { data: { name: 'E2E User', email, password: 'secret-pass-1' } });
    expect(reg.status()).toBe(201);
    const regBody = await reg.json();
    expect(regBody.status).toBe('success');
    expect(regBody.user.email).toBe(email);
    expect(regBody.token).toMatch(/^[0-9a-f]{32,}$/);

    const login = await request.post(`${API_URL}/api/auth/login`, { data: { email, password: 'secret-pass-1' } });
    expect(login.status()).toBe(200);
    const token = (await login.json()).token as string;
    expect(token).not.toBe(regBody.token);

    const auth = { Authorization: `Bearer ${token}` };
    const me = await request.get(`${API_URL}/api/auth/me`, { headers: auth });
    expect(me.status()).toBe(200);
    expect((await me.json()).user.name).toBe('E2E User');

    const out = await request.post(`${API_URL}/api/auth/logout`, { headers: auth });
    expect(out.status()).toBe(200);
    expect((await request.get(`${API_URL}/api/auth/me`, { headers: auth })).status()).toBe(401);
  });

  test('duplicate email, wrong password and invalid input are rejected', async ({ request }) => {
    const email = unique();
    expect((await request.post(`${API_URL}/api/auth/register`, { data: { name: 'Dup', email, password: 'secret-pass-1' } })).status()).toBe(201);
    const dup = await request.post(`${API_URL}/api/auth/register`, { data: { name: 'Dup', email, password: 'secret-pass-1' } });
    expect(dup.status()).toBe(409);
    const bad = await request.post(`${API_URL}/api/auth/login`, { data: { email, password: 'wrong-password' } });
    expect(bad.status()).toBe(401);
    expect((await bad.json()).message).toBe('Invalid email or password.');
    const invalid = await request.post(`${API_URL}/api/auth/register`, { data: { name: '', email: 'not-an-email', password: 'short' } });
    expect(invalid.status()).toBe(422);
    const errors = (await invalid.json()).errors;
    expect(Object.keys(errors)).toEqual(expect.arrayContaining(['name', 'email', 'password']));
    expect((await request.get(`${API_URL}/api/auth/me`)).status()).toBe(401);
  });

  test('CORS preflight allows the Authorization header from the frontend origin', async ({ request }) => {
    const res = await request.fetch(`${API_URL}/api/auth/me`, {
      method: 'OPTIONS',
      headers: { Origin: 'http://localhost:4200', 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'authorization' },
    });
    expect(res.status()).toBe(204);
    expect(res.headers()['access-control-allow-headers']).toContain('Authorization');
  });
});
