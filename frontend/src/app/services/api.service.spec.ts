import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { getAppConfig } from '../core/app-config';
import { ApiService, FlightInput } from './api.service';
import { HEALTH, makeResults, makeSummary, useApiBase } from '../testing/test-helpers';

describe('ApiService', () => {
  let service: ApiService;
  let http: HttpTestingController;

  beforeEach(async () => {
    await useApiBase('http://api.test');
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(ApiService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('builds the health URL from the runtime config', () => {
    let body: unknown;
    service.health().subscribe((r) => (body = r));
    const req = http.expectOne('http://api.test/api/health');
    expect(req.request.method).toBe('GET');
    req.flush(HEALTH);
    expect(body).toEqual(HEALTH);
  });

  it('requests the summary endpoint', () => {
    let count = 0;
    service.summary().subscribe((r) => (count = r.experiment_count));
    const req = http.expectOne('http://api.test/api/summary');
    expect(req.request.method).toBe('GET');
    req.flush(makeSummary());
    expect(count).toBe(36);
  });

  it('sends the setting filter as a query parameter', () => {
    let rows = 0;
    service.results('pre_departure').subscribe((r) => (rows = r.results.length));
    const req = http.expectOne((r) => r.url === 'http://api.test/api/results');
    expect(req.request.params.get('setting')).toBe('pre_departure');
    req.flush(makeResults('pre_departure'));
    expect(rows).toBe(3);
  });

  it('uses a different filter value for the paper_style setting', () => {
    service.results('paper_style').subscribe();
    const req = http.expectOne((r) => r.url === 'http://api.test/api/results');
    expect(req.request.params.get('setting')).toBe('paper_style');
    req.flush(makeResults());
  });

  it('posts the flight as JSON to the staged prediction endpoint', () => {
    const flight: FlightInput = { scheduled_hour: 9, distance_miles: 300, carrier: 'DL', origin: 'ATL', destination: 'MCO' };
    service.predictStaged(flight).subscribe();
    const req = http.expectOne('http://api.test/api/predict/staged');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(flight);
    req.flush({ status: 'ok', message: 'done' });
  });

  it('uses relative URLs when the runtime apiBaseUrl is empty', async () => {
    await useApiBase('');
    service.health().subscribe();
    http.expectOne('/api/health').flush(HEALTH);
    expect(getAppConfig().apiBaseUrl).toBe('');
  });

  it('propagates a 503 response as an HttpErrorResponse carrying the body', () => {
    let error: HttpErrorResponse | undefined;
    service.predictStaged({ scheduled_hour: 1, distance_miles: 1, carrier: 'AA', origin: 'JFK', destination: 'LAX' })
      .subscribe({ error: (e: HttpErrorResponse) => (error = e) });
    http.expectOne('http://api.test/api/predict/staged')
      .flush({ status: 'unavailable', message: 'No model', required_artifacts: ['model.pkl'] }, { status: 503, statusText: 'Service Unavailable' });
    expect(error?.status).toBe(503);
    expect((error?.error as { required_artifacts: string[] }).required_artifacts).toEqual(['model.pkl']);
  });

  it('reports a network failure with status 0', () => {
    let error: HttpErrorResponse | undefined;
    service.summary().subscribe({ error: (e: HttpErrorResponse) => (error = e) });
    http.expectOne('http://api.test/api/summary').error(new ProgressEvent('error'));
    expect(error?.status).toBe(0);
  });
});
