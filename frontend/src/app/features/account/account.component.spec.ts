import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AccountComponent } from './account.component';
import { TOKEN_KEY } from '../../services/auth.service';
import { useApiBase } from '../../testing/test-helpers';

const API = 'http://api.test';
const USER = { id: 1, name: 'Ada Lovelace', email: 'ada@example.com' };

describe('AccountComponent', () => {
  let fixture: ComponentFixture<AccountComponent>;
  let http: HttpTestingController;

  const el = <T extends HTMLElement = HTMLElement>(id: string): T | null => fixture.nativeElement.querySelector(`[data-testid="${id}"]`);
  const click = (id: string): void => { el(id)?.click(); fixture.detectChanges(); };
  /** Newly rendered ngModel inputs get their initial value on a microtask; wait before typing. */
  const clickAndSettle = async (id: string): Promise<void> => { click(id); await fixture.whenStable(); };

  async function fill(id: string, value: string): Promise<void> {
    const input = el<HTMLInputElement>(id) as HTMLInputElement;
    input.value = value;
    input.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    await fixture.whenStable();
  }

  async function create(token?: string): Promise<void> {
    localStorage.removeItem(TOKEN_KEY);
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    }
    await useApiBase(API);
    await TestBed.configureTestingModule({
      imports: [AccountComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(AccountComponent);
    fixture.detectChanges();
  }

  afterEach(() => {
    http.verify({ ignoreCancelled: true });
    localStorage.removeItem(TOKEN_KEY);
  });

  it('starts in sign-in mode without a name field and makes no request without a token', async () => {
    await create();
    expect(el('auth-panel')).toBeTruthy();
    expect(el('auth-name')).toBeNull();
    expect(el('auth-email')).toBeTruthy();
    expect(el('auth-password')).toBeTruthy();
    expect(el('auth-submit')?.textContent).toContain('Sign in');
  });

  it('toggles to register mode and shows the name field', async () => {
    await create();
    click('auth-mode-register');
    expect(el('auth-name')).toBeTruthy();
    expect(el('auth-submit')?.textContent).toContain('Create account');
    click('auth-mode-login');
    expect(el('auth-name')).toBeNull();
  });

  it('shows client-side validation messages and sends nothing when invalid', async () => {
    await create();
    await clickAndSettle('auth-mode-register');
    await fill('auth-email', 'not-an-email');
    await fill('auth-password', 'short');
    click('auth-submit');
    expect(el('auth-name-error')?.textContent).toContain('1 to 80');
    expect(el('auth-email-error')?.textContent).toContain('valid email');
    expect(el('auth-password-error')?.textContent).toContain('8 to 200');
    http.expectNone(`${API}/api/auth/register`);
  });

  it('registers a user and then shows the signed-in state', async () => {
    await create();
    await clickAndSettle('auth-mode-register');
    await fill('auth-name', 'Ada Lovelace');
    await fill('auth-email', 'ada@example.com');
    await fill('auth-password', 'longenough');
    click('auth-submit');
    const req = http.expectOne(`${API}/api/auth/register`);
    expect(req.request.body).toEqual({ name: 'Ada Lovelace', email: 'ada@example.com', password: 'longenough' });
    req.flush({ status: 'success', user: USER, token: 'tok' }, { status: 201, statusText: 'Created' });
    fixture.detectChanges();
    expect(el('auth-user')?.textContent).toContain('Ada Lovelace');
    expect(el('auth-user')?.textContent).toContain('ada@example.com');
    expect(el('auth-logout')).toBeTruthy();
    expect(el('auth-email')).toBeNull();
  });

  it('shows the server error on a failed sign-in', async () => {
    await create();
    await fill('auth-email', 'ada@example.com');
    await fill('auth-password', 'wrongpass');
    click('auth-submit');
    http.expectOne(`${API}/api/auth/login`).flush(
      { status: 'error', message: 'Invalid email or password.' }, { status: 401, statusText: 'Unauthorized' });
    fixture.detectChanges();
    expect(el('auth-error')?.textContent).toContain('Invalid email or password.');
    expect(el('auth-user')).toBeNull();
  });

  it('shows the 409 message and 422 field errors from the server', async () => {
    await create();
    await clickAndSettle('auth-mode-register');
    await fill('auth-name', 'Ada');
    await fill('auth-email', 'ada@example.com');
    await fill('auth-password', 'longenough');
    click('auth-submit');
    http.expectOne(`${API}/api/auth/register`).flush(
      { status: 'error', message: 'An account with this email already exists.' }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    expect(el('auth-error')?.textContent).toContain('already exists');
    click('auth-submit');
    http.expectOne(`${API}/api/auth/register`).flush(
      { status: 'error', message: 'Validation failed.', errors: { email: 'Email is not acceptable.' } }, { status: 422, statusText: 'Unprocessable Entity' });
    fixture.detectChanges();
    expect(el('auth-error')?.textContent).toContain('Email is not acceptable.');
    expect(el('auth-email-error')?.textContent).toContain('Email is not acceptable.');
  });

  it('restores a stored session on init', async () => {
    await create('tok');
    const req = http.expectOne(`${API}/api/auth/me`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer tok');
    req.flush({ status: 'success', user: USER });
    fixture.detectChanges();
    expect(el('auth-user')?.textContent).toContain('Signed in as');
    expect(el('auth-user')?.textContent).toContain('ada@example.com');
  });

  it('falls back to the form when the stored token is rejected', async () => {
    await create('stale');
    http.expectOne(`${API}/api/auth/me`).flush({ status: 'error', message: 'Not signed in.' }, { status: 401, statusText: 'Unauthorized' });
    fixture.detectChanges();
    expect(el('auth-user')).toBeNull();
    expect(el('auth-email')).toBeTruthy();
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it('signs out and returns to the form', async () => {
    await create('tok');
    http.expectOne(`${API}/api/auth/me`).flush({ status: 'success', user: USER });
    fixture.detectChanges();
    click('auth-logout');
    const req = http.expectOne(`${API}/api/auth/logout`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer tok');
    req.flush({ status: 'success', message: 'Signed out.' });
    fixture.detectChanges();
    expect(el('auth-user')).toBeNull();
    expect(el('auth-submit')).toBeTruthy();
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });
});
