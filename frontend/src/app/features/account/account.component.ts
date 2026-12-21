import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AuthError, AuthService } from '../../services/auth.service';

type Mode = 'login' | 'register';
type Field = 'name' | 'email' | 'password';

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

@Component({
  selector: 'app-account',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './account.component.html',
  styles: []
})
export class AccountComponent implements OnInit {
  readonly auth = inject(AuthService);

  mode = signal<Mode>('login');
  submitting = signal(false);
  submitted = signal(false);
  serverError = signal('');
  serverFieldErrors = signal<Partial<Record<Field, string>>>({});

  name = '';
  email = '';
  password = '';

  ngOnInit(): void {
    this.auth.restore().subscribe();
  }

  setMode(mode: Mode): void {
    this.mode.set(mode);
    this.submitted.set(false);
    this.serverError.set('');
    this.serverFieldErrors.set({});
  }

  /** Client-side messages mirror the server rules: name 1-80, valid email, password 8-200. */
  validate(): Partial<Record<Field, string>> {
    const errors: Partial<Record<Field, string>> = {};
    const name = this.name.trim();
    if (this.mode() === 'register' && (name.length < 1 || name.length > 80)) {
      errors.name = 'Name must be 1 to 80 characters.';
    }
    if (!EMAIL_PATTERN.test(this.email.trim())) {
      errors.email = 'Enter a valid email address.';
    }
    if (this.mode() === 'register') {
      if (this.password.length < 8 || this.password.length > 200) {
        errors.password = 'Password must be 8 to 200 characters.';
      }
    } else if (this.password.length < 1) {
      errors.password = 'Enter your password.';
    }
    return errors;
  }

  fieldError(field: Field): string {
    if (!this.submitted()) {
      return '';
    }
    return this.validate()[field] ?? this.serverFieldErrors()[field] ?? '';
  }

  submit(): void {
    this.submitted.set(true);
    this.serverError.set('');
    this.serverFieldErrors.set({});
    if (Object.keys(this.validate()).length > 0) {
      return;
    }
    this.submitting.set(true);
    const email = this.email.trim();
    const request =
      this.mode() === 'register'
        ? this.auth.register({ name: this.name.trim(), email, password: this.password })
        : this.auth.login({ email, password: this.password });
    request.subscribe({
      next: () => {
        this.submitting.set(false);
        this.submitted.set(false);
        this.password = '';
      },
      error: (error: AuthError) => {
        this.submitting.set(false);
        this.serverFieldErrors.set(error.fieldErrors);
        const details = Object.values(error.fieldErrors).join(' ');
        this.serverError.set(details ? `${error.message} ${details}` : error.message);
      }
    });
  }

  signOut(): void {
    this.auth.logout().subscribe(() => {
      this.name = '';
      this.email = '';
      this.password = '';
      this.submitted.set(false);
    });
  }
}
