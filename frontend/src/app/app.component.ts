import { Component, OnInit, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AccountComponent } from './features/account/account.component';
import { forkJoin } from 'rxjs';
import {
  ApiService,
  BenchmarkRow,
  FlightInput,
  HealthResponse,
  PredictionResponse,
  ResultsResponse,
  Setting,
  SummaryResponse,
} from './services/api.service';

type PredictionView = { kind: 'unavailable' | 'invalid' | 'network'; message: string; details: string[] };

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [DecimalPipe, FormsModule, AccountComponent],
  templateUrl: './app.component.html',
  styles: []
})
export class AppComponent implements OnInit {
  title = 'Flight Delay Prediction Benchmark';
  health = signal<HealthResponse | null>(null);
  summary = signal<SummaryResponse | null>(null);
  results = signal<ResultsResponse | null>(null);
  selectedSetting = signal<Setting>('paper_style');
  status = signal<'loading' | 'ready' | 'error'>('loading');
  errorMessage = signal('');

  flight: FlightInput = { scheduled_hour: 14, distance_miles: 800, carrier: 'AA', origin: 'JFK', destination: 'LAX' };
  submitting = signal(false);
  prediction = signal<PredictionView | null>(null);

  constructor(private readonly api: ApiService) {}

  ngOnInit(): void {
    this.loadData();
  }

  /** Every figure on the page comes from the PHP REST API (a cross-origin call guarded by CORS). */
  loadData(): void {
    this.status.set('loading');
    forkJoin({
      health: this.api.health(),
      summary: this.api.summary(),
      results: this.api.results(this.selectedSetting()),
    }).subscribe({
      next: ({ health, summary, results }) => {
        this.health.set(health);
        this.summary.set(summary);
        this.results.set(results);
        this.status.set('ready');
      },
      error: (error: HttpErrorResponse) => {
        this.status.set('error');
        this.errorMessage.set(
          error.status === 0
            ? 'Unable to connect to the PHP backend. Check that it is running and that CORS allows this origin.'
            : `The PHP backend answered with HTTP ${error.status}.`
        );
      }
    });
  }

  loadResults(setting: Setting): void {
    this.selectedSetting.set(setting);
    this.api.results(setting).subscribe({
      next: (results) => this.results.set(results),
      error: () => {
        this.status.set('error');
        this.errorMessage.set('The benchmark results could not be loaded from the PHP backend.');
      }
    });
  }

  submitFlight(): void {
    this.submitting.set(true);
    this.prediction.set(null);
    this.api.predictStaged(this.flight).subscribe({
      next: () => this.submitting.set(false),
      error: (error: HttpErrorResponse) => {
        this.submitting.set(false);
        const body = error.error as PredictionResponse | null;
        if (error.status === 0 || !body) {
          this.prediction.set({ kind: 'network', message: 'The PHP backend could not be reached.', details: [] });
        } else if (error.status === 503) {
          this.prediction.set({ kind: 'unavailable', message: body.message, details: body.required_artifacts ?? [] });
        } else {
          this.prediction.set({ kind: 'invalid', message: body.message, details: body.missing_fields ?? [] });
        }
      }
    });
  }

  getAccuracy(row: BenchmarkRow): number {
    return row.test_accuracy * 100;
  }

  getConfidence(row: BenchmarkRow): number {
    return Math.max(0, 100 - row.cv_accuracy_std * 100);
  }
}
