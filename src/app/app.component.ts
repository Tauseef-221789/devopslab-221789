import { Component, OnInit, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';

interface BenchmarkRow {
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

interface SummaryResponse {
  status: string;
  source: string;
  experiment_count: number;
  paper_style_count: number;
  pre_departure_count: number;
  best_paper: BenchmarkRow;
  best_pre_departure: BenchmarkRow;
  published_comparison: { accuracy: number; f1_macro: number; mcc: number; roc_auc: number };
}

interface ResultsResponse {
  status: string;
  source: string;
  setting: string;
  count: number;
  average_test_accuracy: number;
  best: BenchmarkRow;
  results: BenchmarkRow[];
}

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [DecimalPipe, FormsModule],
  templateUrl: './app.component.html',
  styles: []
})
export class AppComponent implements OnInit {
  title = 'Flight Delay Prediction Benchmark';
  summary = signal<SummaryResponse | null>(null);
  results = signal<ResultsResponse | null>(null);
  selectedSetting = signal<'paper_style' | 'pre_departure'>('paper_style');
  apiStatus = signal<'loading' | 'connected' | 'error'>('loading');
  errorMessage = signal('');
  stagedPayload = {
    scheduled_hour: 12,
    distance_miles: 800,
    carrier: 'AA',
    origin: 'DFW',
    destination: 'LAX'
  };
  stagedStatus = signal<'idle' | 'loading' | 'unavailable' | 'validation-error'>('idle');
  stagedMessage = signal('');

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    this.loadData();
  }

  private apiUrl(path: string): string {
    const host = window.location.hostname;
    if (host === 'localhost' || host === '127.0.0.1') {
      return `${window.location.protocol}//${host}:5000${path}`;
    }
    return path;
  }

  loadData(): void {
    this.apiStatus.set('loading');
    this.http.get<SummaryResponse>(this.apiUrl('/api/summary')).subscribe({
      next: (summary) => {
        this.summary.set(summary);
        this.loadResults(this.selectedSetting());
      },
      error: () => {
        this.apiStatus.set('error');
        this.errorMessage.set('The Flask API could not be reached. Start the Docker stack or Flask backend, then retry.');
      }
    });
  }

  loadResults(setting: 'paper_style' | 'pre_departure'): void {
    this.selectedSetting.set(setting);
    this.http.get<ResultsResponse>(this.apiUrl(`/api/results?setting=${setting}`)).subscribe({
      next: (results) => {
        this.results.set(results);
        this.apiStatus.set('connected');
      },
      error: () => {
        this.apiStatus.set('error');
        this.errorMessage.set('The benchmark result endpoint returned an error.');
      }
    });
  }

  getAccuracy(row: BenchmarkRow): number {
    return row.test_accuracy * 100;
  }

  getConfidence(row: BenchmarkRow): number {
    return Math.max(0, 100 - row.cv_accuracy_std * 100);
  }

  predictStaged(): void {
    this.stagedStatus.set('loading');
    this.stagedMessage.set('Validating inputs and checking model availability…');
    this.http.post<{ status: string; message: string }>(this.apiUrl('/api/predict/staged'), this.stagedPayload).subscribe({
      next: () => {
        this.stagedStatus.set('unavailable');
        this.stagedMessage.set('The model endpoint returned no prediction artifact.');
      },
      error: (error) => {
        const payload = error.error || {};
        if (error.status === 503) {
          this.stagedStatus.set('unavailable');
          this.stagedMessage.set(payload.message || 'The trained staged prediction artifacts are not available.');
        } else {
          this.stagedStatus.set('validation-error');
          this.stagedMessage.set(payload.message || 'The staged prediction request was rejected.');
        }
      }
    });
  }
}
