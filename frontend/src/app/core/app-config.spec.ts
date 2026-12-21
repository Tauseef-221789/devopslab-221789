import { getAppConfig, loadAppConfig } from './app-config';

function fakeFetch(body: unknown, ok = true): typeof fetch {
  return (() => Promise.resolve({ ok, json: () => Promise.resolve(body) } as Response)) as typeof fetch;
}

describe('app-config', () => {
  it('reads apiBaseUrl from assets/config.json and strips trailing slashes', async () => {
    const config = await loadAppConfig(fakeFetch({ apiBaseUrl: 'https://api.example.org///' }));
    expect(config.apiBaseUrl).toBe('https://api.example.org');
    expect(getAppConfig().apiBaseUrl).toBe('https://api.example.org');
  });

  it('accepts an empty apiBaseUrl (same origin behind the nginx /api proxy)', async () => {
    const config = await loadAppConfig(fakeFetch({ apiBaseUrl: '' }));
    expect(config.apiBaseUrl).toBe('');
  });

  it('falls back to the localhost default when apiBaseUrl is not a string', async () => {
    const config = await loadAppConfig(fakeFetch({ apiBaseUrl: 42 }));
    expect(config.apiBaseUrl).toBe('http://localhost:5000');
  });

  it('requests assets/config.json without caching', async () => {
    const spy = jasmine.createSpy('fetch').and.returnValue(
      Promise.resolve({ ok: true, json: () => Promise.resolve({ apiBaseUrl: 'http://x' }) } as Response)
    );
    await loadAppConfig(spy as unknown as typeof fetch);
    expect(spy).toHaveBeenCalledWith('assets/config.json', { cache: 'no-store' });
  });

  it('keeps the previous config when the server answers with an error status', async () => {
    await loadAppConfig(fakeFetch({ apiBaseUrl: 'http://previous.test' }));
    const config = await loadAppConfig(fakeFetch({ apiBaseUrl: 'http://ignored.test' }, false));
    expect(config.apiBaseUrl).toBe('http://previous.test');
  });

  it('does not throw when the fetch fails and logs a warning', async () => {
    await loadAppConfig(fakeFetch({ apiBaseUrl: 'http://previous.test' }));
    const warn = spyOn(console, 'warn');
    const failing = (() => Promise.reject(new Error('offline'))) as typeof fetch;
    const config = await loadAppConfig(failing);
    expect(config.apiBaseUrl).toBe('http://previous.test');
    expect(warn).toHaveBeenCalled();
  });
});
