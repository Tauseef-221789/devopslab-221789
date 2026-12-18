import { Component, OnInit, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import * as Papa from 'papaparse';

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
  dataSource = signal<'api' | 'static'>('api');
  private staticRows: BenchmarkRow[] = [];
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
        this.dataSource.set('api');
        this.summary.set(summary);
        this.loadResults(this.selectedSetting());
      },
      error: () => this.loadStatic()
    });
  }

  loadResults(setting: 'paper_style' | 'pre_departure'): void {
    this.selectedSetting.set(setting);
    if (this.dataSource() === 'static') {
      this.results.set(this.buildResults(setting));
      return;
    }
    this.http.get<ResultsResponse>(this.apiUrl(`/api/results?setting=${setting}`)).subscribe({
      next: (results) => {
        this.results.set(results);
        this.apiStatus.set('connected');
      },
      error: () => this.loadStatic()
    });
  }

  // GitHub Pages has no Flask API, so fall back to the same CSV the backend serves.
  private loadStatic(): void {
    this.http.get('assets/flight_delay_results.csv', { responseType: 'text' }).subscribe({
      next: (csv) => {
        const parsed = Papa.parse<BenchmarkRow>(csv, { header: true, dynamicTyping: true, skipEmptyLines: true });
        this.staticRows = parsed.data;
        const paper = this.staticRows.filter(r => r.Setting === 'paper_style');
        const pre = this.staticRows.filter(r => r.Setting === 'pre_departure');
        if (!paper.length || !pre.length) {
          this.apiStatus.set('error');
          this.errorMessage.set('The bundled benchmark CSV is empty or malformed.');
          return;
        }
        const best = (rows: BenchmarkRow[]) => rows.reduce((a, b) => (b.test_accuracy > a.test_accuracy ? b : a));
        this.dataSource.set('static');
        this.summary.set({
          status: 'success',
          source: 'assets/flight_delay_results.csv',
          experiment_count: this.staticRows.length,
          paper_style_count: paper.length,
          pre_departure_count: pre.length,
          best_paper: best(paper),
          best_pre_departure: best(pre),
          published_comparison: { accuracy: 0.90, f1_macro: 0.90, mcc: 0.73, roc_auc: 0.87 }
        });
        this.results.set(this.buildResults(this.selectedSetting()));
        this.apiStatus.set('connected');
      },
      error: () => {
        this.apiStatus.set('error');
        this.errorMessage.set('Neither the Flask API nor the bundled benchmark CSV could be loaded.');
      }
    });
  }

  private buildResults(setting: 'paper_style' | 'pre_departure'): ResultsResponse {
    const rows = this.staticRows.filter(r => r.Setting === setting);
    const best = rows.reduce((a, b) => (b.test_accuracy > a.test_accuracy ? b : a));
    return {
      status: 'success',
      source: 'assets/flight_delay_results.csv',
      setting,
      count: rows.length,
      average_test_accuracy: rows.reduce((t, r) => t + r.test_accuracy, 0) / rows.length,
      best,
      results: rows
    };
  }

  getAccuracy(row: BenchmarkRow): number {
    return row.test_accuracy * 100;
  }

  getConfidence(row: BenchmarkRow): number {
    return Math.max(0, 100 - row.cv_accuracy_std * 100);
  }

  predictStaged(): void {
    if (this.dataSource() === 'static') {
      this.stagedStatus.set('unavailable');
      this.stagedMessage.set('Two-stage prediction needs the Flask API and trained model artifacts, which are not available on this static site.');
      return;
    }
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
