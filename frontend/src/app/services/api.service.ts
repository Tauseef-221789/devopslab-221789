import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { getAppConfig } from '../core/app-config';

export type Setting = 'paper_style' | 'pre_departure';

export interface BenchmarkRow {
  Setting: string;
  Model: string;
  Sampler: string;
  train_rows: number;
  cv_accuracy: number;
  cv_accuracy_std: number;
  cv_f1_macro: number;
  cv_mcc: number;
  cv_roc_auc: number;
  test_accuracy: number;
  test_precision_macro: number;
  test_recall_macro: number;
  test_f1_macro: number;
  test_f1_weighted: number;
  test_mcc: number;
  test_roc_auc: number;
  seconds: number;
}

export interface HealthResponse {
  status: string;
  message: string;
  source: string;
  version: string;
  php: string;
}

export interface SummaryResponse {
  status: string;
  source: string;
  experiment_count: number;
  paper_style_count: number;
  pre_departure_count: number;
  best_paper: BenchmarkRow;
  best_pre_departure: BenchmarkRow;
  published_comparison: Record<'accuracy' | 'f1_macro' | 'mcc' | 'roc_auc', number>;
}

export interface ResultsResponse {
  status: string;
  source: string;
  setting: string;
  count: number;
  average_test_accuracy: number;
  best: BenchmarkRow;
  results: BenchmarkRow[];
}

export interface FlightInput {
  scheduled_hour: number | null;
  distance_miles: number | null;
  carrier: string;
  origin: string;
  destination: string;
}

export interface PredictionResponse {
  status: string;
  message: string;
  required_artifacts?: string[];
  missing_fields?: string[];
}

/** Thin typed client for the PHP REST API. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  constructor(private readonly http: HttpClient) {}

  private url(path: string): string {
    return `${getAppConfig().apiBaseUrl}${path}`;
  }

  health(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(this.url('/api/health'));
  }

  summary(): Observable<SummaryResponse> {
    return this.http.get<SummaryResponse>(this.url('/api/summary'));
  }

  results(setting: Setting): Observable<ResultsResponse> {
    return this.http.get<ResultsResponse>(this.url('/api/results'), { params: new HttpParams().set('setting', setting) });
  }

  predictStaged(input: FlightInput): Observable<PredictionResponse> {
    return this.http.post<PredictionResponse>(this.url('/api/predict/staged'), input);
  }
}
