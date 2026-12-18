/**
 * Runtime configuration, loaded from assets/config.json before the app bootstraps.
 * In Docker the file is generated from API_BASE_URL when the container starts, so a single
 * image works on localhost (API on port 5000, a cross-origin call that needs CORS) and behind
 * the nginx /api proxy on a server (empty value = same origin).
 */
export interface AppConfig {
  apiBaseUrl: string;
}

const DEFAULT_CONFIG: AppConfig = { apiBaseUrl: 'http://localhost:5000' };

let current: AppConfig = DEFAULT_CONFIG;

export async function loadAppConfig(fetchFn: typeof fetch = fetch): Promise<AppConfig> {
  try {
    const response = await fetchFn('assets/config.json', { cache: 'no-store' });
    if (response.ok) {
      const body = (await response.json()) as Partial<AppConfig>;
      current = { apiBaseUrl: typeof body.apiBaseUrl === 'string' ? body.apiBaseUrl.replace(/\/+$/, '') : DEFAULT_CONFIG.apiBaseUrl };
    }
  } catch (error) {
    console.warn('Runtime config not available, using defaults.', error);
  }
  return current;
}

export function getAppConfig(): AppConfig {
  return current;
}
