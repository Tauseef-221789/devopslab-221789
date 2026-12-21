import { loadAppConfig } from '../core/app-config';
import { BenchmarkRow, ResultsResponse, SummaryResponse, HealthResponse } from '../services/api.service';

/** Points the runtime config at a fake API origin without any real network access. */
export async function useApiBase(apiBaseUrl: string): Promise<void> {
  const fakeFetch = (() =>
    Promise.resolve({ ok: true, json: () => Promise.resolve({ apiBaseUrl }) } as Response)) as typeof fetch;
  await loadAppConfig(fakeFetch);
}

export function makeRow(overrides: Partial<BenchmarkRow> = {}): BenchmarkRow {
  return {
    Setting: 'paper_style',
    Model: 'Random Forest',
    Sampler: 'ROS',
    train_rows: 1000,
    cv_accuracy: 0.85,
    cv_accuracy_std: 0.01,
    cv_f1_macro: 0.6,
    cv_mcc: 0.5,
    cv_roc_auc: 0.8,
    test_accuracy: 0.9,
    test_precision_macro: 0.7,
    test_recall_macro: 0.7,
    test_f1_macro: 0.71,
    test_f1_weighted: 0.88,
    test_mcc: 0.55,
    test_roc_auc: 0.82,
    seconds: 3.2,
    ...overrides,
  };
}

export const HEALTH: HealthResponse = { status: 'ok', message: 'up', source: 'csv', version: '1.2.3', php: '8.3.0' };

export function makeSummary(): SummaryResponse {
  const best = makeRow();
  return {
    status: 'ok',
    source: 'csv',
    experiment_count: 36,
    paper_style_count: 18,
    pre_departure_count: 18,
    best_paper: best,
    best_pre_departure: makeRow({ Setting: 'pre_departure', test_accuracy: 0.7 }),
    published_comparison: { accuracy: 0.9, f1_macro: 0.91, mcc: 0.74, roc_auc: 0.87 },
  };
}

export function makeResults(setting = 'paper_style'): ResultsResponse {
  const rows = [
    makeRow({ Setting: setting, Model: 'Random Forest', Sampler: 'ROS', test_accuracy: 0.9 }),
    makeRow({ Setting: setting, Model: 'Decision Tree', Sampler: 'SMOTE', test_accuracy: 0.8 }),
    makeRow({ Setting: setting, Model: 'KNN', Sampler: 'ADASYN', test_accuracy: 0.6 }),
  ];
  return { status: 'ok', source: 'csv', setting, count: rows.length, average_test_accuracy: 0.7667, best: rows[0], results: rows };
}
