import { Component, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { HeaderComponent } from './features/header/header.component';
import { QuickMetricsComponent } from './features/quick-metrics/quick-metrics.component';
import { PaperViewerComponent } from './features/paper-viewer/paper-viewer.component';
import { FeatureComparisonComponent } from './features/feature-comparison/feature-comparison.component';
import { EdaDashboardComponent } from './features/eda-dashboard/eda-dashboard.component';
import { BenchmarkMatrixComponent } from './features/benchmark-matrix/benchmark-matrix.component';
import { StatisticalSignificanceComponent } from './features/statistical-significance/statistical-significance.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    HeaderComponent,
    QuickMetricsComponent,
    PaperViewerComponent,
    FeatureComparisonComponent,
    EdaDashboardComponent,
    BenchmarkMatrixComponent,
    StatisticalSignificanceComponent
  ],
  templateUrl: './app.component.html',
  styles: []
})
export class AppComponent {
  title = 'Flight Delay Prediction Benchmark';
  flaskMessage = signal('');
  flaskStatus = signal<'idle' | 'success' | 'error'>('idle');

  constructor(private http: HttpClient) {}

  getFlaskMessage(): void {
    const apiUrl = `${window.location.protocol}//${window.location.hostname}:5000/api/hello`;
    this.http.get<{ message: string; status: string }>(apiUrl).subscribe({
      next: (response) => {
        this.flaskMessage.set(response.message);
        this.flaskStatus.set('success');
      },
      error: () => {
        this.flaskMessage.set('Unable to connect to Flask backend.');
        this.flaskStatus.set('error');
      }
    });
  }
}
