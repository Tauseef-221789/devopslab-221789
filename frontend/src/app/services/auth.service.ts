import { Injectable, computed, signal } from '@angular/core';
import { HttpClient, HttpErrorResponse, HttpHeaders } from '@angular/common/http';
import { Observable, catchError, map, of, tap, throwError } from 'rxjs';
import { getAppConfig } from '../core/app-config';

export const TOKEN_KEY = 'fd_token';

export interface AuthUser {
  id: number | string;
  name: string;
  email: string;
}

export interface AuthResponse {
  status: string;
  user: AuthUser;
  token: string;
}

export interface AuthError {
  status: number;
  message: string;
  fieldErrors: Partial<Record<'name' | 'email' | 'password', string>>;
}

export interface RegisterInput {
  name: string;
  email: string;
  password: string;
}

export interface LoginInput {
  email: string;
  password: string;
}

/** Turns any HTTP failure into a message the account panel can show. */
export function toAuthError(error: unknown): AuthError {
  const http = error as Partial<HttpErrorResponse> | null;
  const status = http?.status ?? 0;
  const body = (http?.error ?? null) as { message?: string; errors?: Record<string, string> } | null;
  if (status === 0 || !body || typeof body !== 'object') {
    return { status, message: 'The server could not be reached. Please try again.', fieldErrors: {} };
  }
  const fieldErrors: AuthError['fieldErrors'] = {};
  if (status === 422 && body.errors) {
    for (const key of ['name', 'email', 'password'] as const) {
      if (typeof body.errors[key] === 'string') {
        fieldErrors[key] = body.errors[key];
      }
    }
  }
  return { status, message: body.message ?? `The server answered with HTTP ${status}.`, fieldErrors };
}

/** Register, sign in, sign out and restore a session against the PHP API. */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly userSignal = signal<AuthUser | null>(null);
  readonly user = this.userSignal.asReadonly();
  readonly isSignedIn = computed(() => this.userSignal() !== null);

  constructor(private readonly http: HttpClient) {}

  private url(path: string): string {
    return `${getAppConfig().apiBaseUrl}${path}`;
  }

  getToken(): string | null {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  }

  private setToken(token: string | null): void {
    try {
      if (token) {
        localStorage.setItem(TOKEN_KEY, token);
      } else {
        localStorage.removeItem(TOKEN_KEY);
      }
    } catch {
      /* storage unavailable: the session simply lasts until reload */
    }
  }

  private authHeaders(token: string): HttpHeaders {
    return new HttpHeaders({ Authorization: `Bearer ${token}` });
  }

  private accept(response: AuthResponse): AuthUser {
    this.setToken(response.token);
    this.userSignal.set(response.user);
    return response.user;
  }

  register(input: RegisterInput): Observable<AuthUser> {
    return this.http.post<AuthResponse>(this.url('/api/auth/register'), input).pipe(
      map((response) => this.accept(response)),
      catchError((error) => throwError(() => toAuthError(error)))
    );
  }

  login(input: LoginInput): Observable<AuthUser> {
    return this.http.post<AuthResponse>(this.url('/api/auth/login'), input).pipe(
      map((response) => this.accept(response)),
      catchError((error) => throwError(() => toAuthError(error)))
    );
  }

  /** Re-reads the signed-in user from the stored token; an invalid token is discarded. */
  restore(): Observable<AuthUser | null> {
    const token = this.getToken();
    if (!token) {
      return of(null);
    }
    return this.http.get<{ status: string; user: AuthUser }>(this.url('/api/auth/me'), { headers: this.authHeaders(token) }).pipe(
      map((response) => {
        this.userSignal.set(response.user);
        return response.user;
      }),
      catchError((error: HttpErrorResponse) => {
        if (error.status === 401) {
          this.setToken(null);
          this.userSignal.set(null);
        }
        return of(null);
      })
    );
  }

  /** Signs out locally even when the server call fails. */
  logout(): Observable<void> {
    const token = this.getToken();
    const finish = (): void => {
      this.setToken(null);
      this.userSignal.set(null);
    };
    if (!token) {
      finish();
      return of(undefined);
    }
    return this.http.post(this.url('/api/auth/logout'), {}, { headers: this.authHeaders(token) }).pipe(
      tap({ next: finish, error: finish }),
      map(() => undefined),
      catchError(() => of(undefined))
    );
  }
}
