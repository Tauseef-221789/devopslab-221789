import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, TestRequest, provideHttpClientTesting } from '@angular/common/http/testing';
import { AppComponent } from './app.component';
import { HEALTH, makeResults, makeSummary, useApiBase } from './testing/test-helpers';

const API = 'http://api.test';

describe('AppComponent', () => {
  let fixture: ComponentFixture<AppComponent>;
  let component: AppComponent;
  let http: HttpTestingController;

  const el = (id: string): HTMLElement | null => fixture.nativeElement.querySelector(`[data-testid="${id}"]`);
  const all = (id: string): HTMLElement[] => Array.from(fixture.nativeElement.querySelectorAll(`[data-testid="${id}"]`));
  const results = (): TestRequest => http.expectOne((r) => r.url === `${API}/api/results`);

  function flushInitialLoad(): void {
    http.expectOne(`${API}/api/health`).flush(HEALTH);
    http.expectOne(`${API}/api/summary`).flush(makeSummary());
    results().flush(makeResults());
    fixture.detectChanges();
  }

  beforeEach(async () => {
    await useApiBase(API);
    await TestBed.configureTestingModule({
      imports: [AppComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(AppComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  afterEach(() => http.verify({ ignoreCancelled: true }));

  it('is created and shows the loading state before the API answers', () => {
    expect(component).toBeTruthy();
    expect(component.status()).toBe('loading');
    expect(fixture.nativeElement.textContent).toContain('Loading benchmark results');
    expect(el('api-status')?.textContent).toContain('Connecting');
    http.expectOne(`${API}/api/health`);
    http.expectOne(`${API}/api/summary`);
    results();
  });

  it('requests health, summary and paper_style results on init', () => {
    expect(results().request.params.get('setting')).toBe('paper_style');
    http.expectOne(`${API}/api/health`);
    http.expectOne(`${API}/api/summary`);
  });

  it('renders one table row per result with model and sampler', () => {
    flushInitialLoad();
    const rows = all('result-row');
    expect(rows.length).toBe(3);
    expect(rows[0].textContent).toContain('Random Forest');
    expect(rows[0].textContent).toContain('ROS');
    expect(rows[2].textContent).toContain('KNN');
  });

  it('shows the API version and the headline numbers', () => {
    flushInitialLoad();
    expect(el('api-status')?.textContent).toContain('v1.2.3');
    expect(el('best-accuracy')?.textContent?.trim()).toBe('90.0%');
    expect(el('experiment-count')?.textContent?.trim()).toBe('3');
  });

  it('switches to the pre-departure setting and reloads the table', () => {
    flushInitialLoad();
    el('setting-pre')!.click();
    const req = results();
    expect(req.request.params.get('setting')).toBe('pre_departure');
    req.flush({ ...makeResults('pre_departure'), count: 1, results: makeResults('pre_departure').results.slice(0, 1) });
    fixture.detectChanges();
    expect(component.selectedSetting()).toBe('pre_departure');
    expect(all('result-row').length).toBe(1);
  });

  it('shows an explanatory error panel when the backend is unreachable and retries on demand', () => {
    http.expectOne(`${API}/api/health`).error(new ProgressEvent('error'));
    fixture.detectChanges();
    expect(component.status()).toBe('error');
    expect(el('error-panel')?.textContent).toContain('Unable to connect to the PHP backend');

    (el('error-panel')!.querySelector('button') as HTMLButtonElement).click();
    const live = (path: string): TestRequest => {
      const open = http.match((r) => r.url === `${API}${path}`).filter((r) => !r.cancelled);
      expect(open.length).toBe(1);
      return open[0];
    };
    live('/api/health').flush(HEALTH);
    live('/api/summary').flush(makeSummary());
    live('/api/results').flush(makeResults());
    fixture.detectChanges();
    expect(component.status()).toBe('ready');
    expect(el('error-panel')).toBeNull();
  });

  it('reports the HTTP status when the backend answers with an error', () => {
    http.expectOne(`${API}/api/health`).flush('boom', { status: 500, statusText: 'Server Error' });
    expect(component.errorMessage()).toContain('HTTP 500');
  });

  it('computes percentage and confidence helpers', () => {
    flushInitialLoad();
    const row = makeResults().best;
    expect(component.getAccuracy(row)).toBeCloseTo(90, 5);
    expect(component.getConfidence(row)).toBeCloseTo(99, 5);
    expect(component.getConfidence({ ...row, cv_accuracy_std: 5 })).toBe(0);
  });

  describe('prediction form', () => {
    beforeEach(() => flushInitialLoad());

    it('is pre-filled with a sample flight', () => {
      expect((el('f-carrier') as HTMLInputElement).value).toBe('AA');
      expect(component.flight.origin).toBe('JFK');
    });

    it('posts the edited flight when the form is submitted', async () => {
      const carrier = el('f-carrier') as HTMLInputElement;
      carrier.value = 'DL';
      carrier.dispatchEvent(new Event('input'));
      el('f-submit')!.click();
      const req = http.expectOne(`${API}/api/predict/staged`);
      expect(req.request.body.carrier).toBe('DL');
      expect(component.submitting()).toBeTrue();
      req.flush({ status: 'ok', message: 'done' });
      expect(component.submitting()).toBeFalse();
    });

    it('lists the missing fields when the API rejects the flight (validation error)', () => {
      component.flight = { scheduled_hour: null, distance_miles: null, carrier: '', origin: 'JFK', destination: 'LAX' };
      component.submitFlight();
      http.expectOne(`${API}/api/predict/staged`).flush(
        { status: 'error', message: 'Invalid flight', missing_fields: ['scheduled_hour', 'carrier'] },
        { status: 422, statusText: 'Unprocessable Entity' }
      );
      fixture.detectChanges();
      const box = el('prediction-result')!;
      expect(box.getAttribute('data-kind')).toBe('invalid');
      expect(box.textContent).toContain('Please fix the flight details');
      expect(box.textContent).toContain('scheduled_hour, carrier');
    });

    it('tells the user honestly that no model is installed (503)', () => {
      component.submitFlight();
      http.expectOne(`${API}/api/predict/staged`).flush(
        { status: 'unavailable', message: 'No trained model', required_artifacts: ['model.joblib'] },
        { status: 503, statusText: 'Service Unavailable' }
      );
      fixture.detectChanges();
      const box = el('prediction-result')!;
      expect(box.getAttribute('data-kind')).toBe('unavailable');
      expect(box.textContent).toContain('Prediction unavailable');
      expect(box.textContent).toContain('model.joblib');
    });

    it('shows a network message when the backend cannot be reached', () => {
      component.submitFlight();
      http.expectOne(`${API}/api/predict/staged`).error(new ProgressEvent('error'));
      fixture.detectChanges();
      expect(el('prediction-result')?.getAttribute('data-kind')).toBe('network');
      expect(component.submitting()).toBeFalse();
    });
  });
});
