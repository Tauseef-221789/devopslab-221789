import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AuthError, AuthService, AuthUser, TOKEN_KEY } from './auth.service';
import { useApiBase } from '../testing/test-helpers';

const USER: AuthUser = { id: 7, name: 'Ada Lovelace', email: 'ada@example.com' };
const OK = { status: 'success', user: USER, token: 'tok-123' };

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  beforeEach(async () => {
    localStorage.removeItem(TOKEN_KEY);
    await useApiBase('http://api.test');
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.removeItem(TOKEN_KEY);
  });

  it('register posts the body, stores the token and exposes the user', () => {
    let result: AuthUser | undefined;
    service.register({ name: 'Ada Lovelace', email: 'ada@example.com', password: 'longenough' }).subscribe((u) => (result = u));
    const req = http.expectOne('http://api.test/api/auth/register');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ name: 'Ada Lovelace', email: 'ada@example.com', password: 'longenough' });
    req.flush(OK, { status: 201, statusText: 'Created' });
    expect(result).toEqual(USER);
    expect(localStorage.getItem(TOKEN_KEY)).toBe('tok-123');
    expect(service.user()).toEqual(USER);
    expect(service.isSignedIn()).toBeTrue();
  });

  it('login posts credentials and stores the token', () => {
    service.login({ email: 'ada@example.com', password: 'longenough' }).subscribe();
    const req = http.expectOne('http://api.test/api/auth/login');
    expect(req.request.body).toEqual({ email: 'ada@example.com', password: 'longenough' });
    req.flush(OK);
    expect(localStorage.getItem(TOKEN_KEY)).toBe('tok-123');
    expect(service.user()?.name).toBe('Ada Lovelace');
  });

  it('restore does nothing without a stored token', () => {
    let result: AuthUser | null | undefined;
    service.restore().subscribe((u) => (result = u));
    expect(result).toBeNull();
    expect(service.user()).toBeNull();
  });

  it('restore calls /me with the bearer token and sets the user', () => {
    localStorage.setItem(TOKEN_KEY, 'tok-123');
    service.restore().subscribe();
    const req = http.expectOne('http://api.test/api/auth/me');
    expect(req.request.method).toBe('GET');
    expect(req.request.headers.get('Authorization')).toBe('Bearer tok-123');
    req.flush({ status: 'success', user: USER });
    expect(service.user()).toEqual(USER);
  });

  it('restore clears the stored token on 401', () => {
    localStorage.setItem(TOKEN_KEY, 'stale');
    service.restore().subscribe();
    http.expectOne('http://api.test/api/auth/me').flush({ status: 'error', message: 'Not signed in.' }, { status: 401, statusText: 'Unauthorized' });
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(service.user()).toBeNull();
  });

  it('restore keeps the token when the server is unreachable', () => {
    localStorage.setItem(TOKEN_KEY, 'tok-123');
    service.restore().subscribe();
    http.expectOne('http://api.test/api/auth/me').error(new ProgressEvent('error'));
    expect(localStorage.getItem(TOKEN_KEY)).toBe('tok-123');
    expect(service.user()).toBeNull();
  });

  it('logout posts with the bearer token and clears the session', () => {
    service.login({ email: 'ada@example.com', password: 'longenough' }).subscribe();
    http.expectOne('http://api.test/api/auth/login').flush(OK);
    service.logout().subscribe();
    const req = http.expectOne('http://api.test/api/auth/logout');
    expect(req.request.method).toBe('POST');
    expect(req.request.headers.get('Authorization')).toBe('Bearer tok-123');
    req.flush({ status: 'success', message: 'Signed out.' });
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(service.user()).toBeNull();
  });

  it('logout still clears the session when the server call fails', () => {
    service.login({ email: 'ada@example.com', password: 'longenough' }).subscribe();
    http.expectOne('http://api.test/api/auth/login').flush(OK);
    service.logout().subscribe();
    http.expectOne('http://api.test/api/auth/logout').error(new ProgressEvent('error'));
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(service.isSignedIn()).toBeFalse();
  });

  it('maps a 422 response to field errors', () => {
    let error: AuthError | undefined;
    service.register({ name: '', email: 'x', password: 'y' }).subscribe({ error: (e: AuthError) => (error = e) });
    http.expectOne('http://api.test/api/auth/register').flush(
      { status: 'error', message: 'Validation failed.', errors: { name: 'Name is required.', password: 'Too short.' } },
      { status: 422, statusText: 'Unprocessable Entity' }
    );
    expect(error?.status).toBe(422);
    expect(error?.message).toBe('Validation failed.');
    expect(error?.fieldErrors).toEqual({ name: 'Name is required.', password: 'Too short.' });
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it('maps 409 and 401 responses to their server messages', () => {
    const errors: AuthError[] = [];
    service.register({ name: 'A', email: 'a@b.co', password: 'longenough' }).subscribe({ error: (e: AuthError) => errors.push(e) });
    http.expectOne('http://api.test/api/auth/register').flush(
      { status: 'error', message: 'An account with this email already exists.' }, { status: 409, statusText: 'Conflict' });
    service.login({ email: 'a@b.co', password: 'wrong' }).subscribe({ error: (e: AuthError) => errors.push(e) });
    http.expectOne('http://api.test/api/auth/login').flush(
      { status: 'error', message: 'Invalid email or password.' }, { status: 401, statusText: 'Unauthorized' });
    expect(errors.map((e) => e.message)).toEqual(['An account with this email already exists.', 'Invalid email or password.']);
    expect(errors.map((e) => e.status)).toEqual([409, 401]);
  });

  it('maps a network failure to a generic message', () => {
    let error: AuthError | undefined;
    service.login({ email: 'a@b.co', password: 'x' }).subscribe({ error: (e: AuthError) => (error = e) });
    http.expectOne('http://api.test/api/auth/login').error(new ProgressEvent('error'));
    expect(error?.status).toBe(0);
    expect(error?.message).toContain('could not be reached');
  });
});
