import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { BenchmarkDataService, BenchmarkRow } from './benchmark-data.service';

const HEADER = 'Setting,Model,Sampler,train_rows,cv_accuracy,test_accuracy,test_precision_macro,test_recall_macro,test_f1_macro,test_f1_weighted,test_mcc,test_roc_auc,seconds';

describe('BenchmarkDataService', () => {
  let service: BenchmarkDataService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(BenchmarkDataService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function load(csv: string): BenchmarkRow[] {
    let rows: BenchmarkRow[] = [];
    service.getBenchmarkData().subscribe((r) => (rows = r));
    const req = http.expectOne('assets/flight_delay_results.csv');
    expect(req.request.method).toBe('GET');
    expect(req.request.responseType).toBe('text');
    req.flush(csv);
    return rows;
  }

  it('parses CSV rows into typed objects', () => {
    const rows = load(`${HEADER}\npaper_style,Random Forest,ROS,1000,0.85,0.9,0.7,0.7,0.71,0.88,0.55,0.82,3.2\n`);
    expect(rows.length).toBe(1);
    expect(rows[0].Model).toBe('Random Forest');
    expect(rows[0].test_accuracy).toBe(0.9);
    expect(typeof rows[0].train_rows).toBe('number');
  });

  it('drops blank and incomplete rows', () => {
    const rows = load(
      `${HEADER}\npaper_style,KNN,ADASYN,10,0.5,0.6,0.5,0.5,0.5,0.5,0.1,0.6,1\n\n,,,,,,,,,,,,\npre_departure,,SMOTE,10,0.5,0.6,0.5,0.5,0.5,0.5,0.1,0.6,1\n`
    );
    expect(rows.map((r) => r.Model)).toEqual(['KNN']);
  });

  it('returns an empty list for a header-only file', () => {
    expect(load(`${HEADER}\n`)).toEqual([]);
  });

  it('surfaces HTTP errors to the subscriber', () => {
    let status = 0;
    service.getBenchmarkData().subscribe({ error: (e: HttpErrorResponse) => (status = e.status) });
    http.expectOne('assets/flight_delay_results.csv').flush('missing', { status: 404, statusText: 'Not Found' });
    expect(status).toBe(404);
  });
});
