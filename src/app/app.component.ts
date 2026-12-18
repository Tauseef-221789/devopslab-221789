import { Component, OnInit, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { DecimalPipe } from '@angular/common';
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
  imports: [DecimalPipe],
  templateUrl: './app.component.html',
  styles: []
})
export class AppComponent implements OnInit {
  title = 'Flight Delay Prediction Benchmark';
  summary = signal<SummaryResponse | null>(null);
  results = signal<ResultsResponse | null>(null);
  selectedSetting = signal<'paper_style' | 'pre_departure'>('paper_style');
  status = signal<'loading' | 'ready' | 'error'>('loading');
  errorMessage = signal('');
  private rows: BenchmarkRow[] = [];

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    this.loadData();
  }

  // The dashboard is fully static: it reads the bundled benchmark CSV and never calls the Flask API.
  loadData(): void {
    this.status.set('loading');
    this.http.get('assets/flight_delay_results.csv', { responseType: 'text' }).subscribe({
      next: (csv) => {
        const parsed = Papa.parse<BenchmarkRow>(csv, { header: true, dynamicTyping: true, skipEmptyLines: true });
        this.rows = parsed.data;
        const paper = this.rows.filter(r => r.Setting === 'paper_style');
        const pre = this.rows.filter(r => r.Setting === 'pre_departure');
        if (!paper.length || !pre.length) {
          this.status.set('error');
          this.errorMessage.set('The benchmark CSV is empty or malformed.');
          return;
        }
        this.summary.set({
          status: 'success',
          source: 'assets/flight_delay_results.csv',
          experiment_count: this.rows.length,
          paper_style_count: paper.length,
          pre_departure_count: pre.length,
          best_paper: this.best(paper),
          best_pre_departure: this.best(pre),
          published_comparison: { accuracy: 0.90, f1_macro: 0.90, mcc: 0.73, roc_auc: 0.87 }
        });
        this.results.set(this.buildResults(this.selectedSetting()));
        this.status.set('ready');
      },
      error: () => {
        this.status.set('error');
        this.errorMessage.set('The bundled benchmark CSV could not be loaded.');
      }
    });
  }

  loadResults(setting: 'paper_style' | 'pre_departure'): void {
    this.selectedSetting.set(setting);
    this.results.set(this.buildResults(setting));
  }

  private best(rows: BenchmarkRow[]): BenchmarkRow {
    return rows.reduce((a, b) => (b.test_accuracy > a.test_accuracy ? b : a));
  }

  private buildResults(setting: 'paper_style' | 'pre_departure'): ResultsResponse {
    const rows = this.rows.filter(r => r.Setting === setting);
    return {
      status: 'success',
      source: 'assets/flight_delay_results.csv',
      setting,
      count: rows.length,
      average_test_accuracy: rows.reduce((t, r) => t + r.test_accuracy, 0) / rows.length,
      best: this.best(rows),
      results: rows
    };
  }

  getAccuracy(row: BenchmarkRow): number {
    return row.test_accuracy * 100;
  }

  getConfidence(row: BenchmarkRow): number {
    return Math.max(0, 100 - row.cv_accuracy_std * 100);
  }
}
