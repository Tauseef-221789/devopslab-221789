<?php

declare(strict_types=1);

namespace App\Controller;

use App\Config;
use App\Http\Request;
use App\Http\Response;
use App\Repository\ResultsRepository;

final class ApiController
{
    private const PAPER = 'paper_style';
    private const PRE_DEPARTURE = 'pre_departure';

    public function __construct(
        private readonly ResultsRepository $results,
        private readonly Config $config,
    ) {
    }

    public function home(Request $request): Response
    {
        return Response::json([
            'message' => 'Welcome to the Flight Delay Benchmark API!',
            'status' => 'success',
        ]);
    }

    public function health(Request $request): Response
    {
        return Response::json([
            'message' => 'PHP backend is healthy',
            'status' => 'success',
            'source' => 'CSV benchmark results',
            'version' => $this->config->version,
            'php' => PHP_VERSION,
        ]);
    }

    public function hello(Request $request): Response
    {
        return Response::json([
            'message' => 'Hello from PHP Backend!',
            'status' => 'success',
        ]);
    }

    public function results(Request $request): Response
    {
        $setting = $request->query['setting'] ?? self::PAPER;
        $model = $request->query['model'] ?? null;

        $rows = $this->results->bySetting($setting);
        if ($model !== null && $model !== '') {
            $rows = array_values(array_filter(
                $rows,
                static fn (array $row): bool => is_string($row['Model']) && strtolower($row['Model']) === strtolower($model),
            ));
        }

        if ($rows === []) {
            return Response::json([
                'status' => 'error',
                'message' => 'No benchmark rows match the requested filters.',
            ], 404);
        }

        $average = array_sum(array_column($rows, 'test_accuracy')) / count($rows);

        return Response::json([
            'status' => 'success',
            'source' => 'dataset/flight_delay_results.csv',
            'setting' => $setting,
            'count' => count($rows),
            'average_test_accuracy' => round($average, 4),
            'best' => ResultsRepository::best($rows),
            'results' => $rows,
        ]);
    }

    public function summary(Request $request): Response
    {
        $paper = $this->results->bySetting(self::PAPER);
        $pre = $this->results->bySetting(self::PRE_DEPARTURE);

        return Response::json([
            'status' => 'success',
            'source' => 'dataset/flight_delay_results.csv',
            'experiment_count' => count($this->results->all()),
            'paper_style_count' => count($paper),
            'pre_departure_count' => count($pre),
            'best_paper' => ResultsRepository::best($paper),
            'best_pre_departure' => ResultsRepository::best($pre),
            'published_comparison' => [
                'accuracy' => 0.90,
                'f1_macro' => 0.90,
                'mcc' => 0.73,
                'roc_auc' => 0.87,
            ],
        ]);
    }

    public function modelStatus(Request $request): Response
    {
        return Response::json([
            'status' => 'success',
            'stage_1_delay_classifier' => 'not_available',
            'stage_2_duration_regressor' => 'not_available',
            'explainable_ai' => 'not_available',
            'message' => 'A raw flight training dataset and trained model artifacts are required. No prediction is produced without them.',
        ]);
    }

    public function predictStaged(Request $request): Response
    {
        $payload = $request->json();
        if ($payload === null) {
            return Response::json(['status' => 'error', 'message' => 'Request body must be valid JSON.'], 400);
        }

        $required = ['scheduled_hour', 'distance_miles', 'carrier', 'origin', 'destination'];
        $missing = array_values(array_filter(
            $required,
            static fn (string $field): bool => !isset($payload[$field]) || $payload[$field] === '',
        ));
        if ($missing !== []) {
            return Response::json([
                'status' => 'error',
                'message' => 'Missing required fields.',
                'missing_fields' => $missing,
            ], 400);
        }

        if (!is_numeric($payload['scheduled_hour']) || !is_numeric($payload['distance_miles'])) {
            return Response::json(['status' => 'error', 'message' => 'scheduled_hour and distance_miles must be numeric.'], 400);
        }
        $hour = (float) $payload['scheduled_hour'];
        $distance = (float) $payload['distance_miles'];
        if ($hour < 0 || $hour > 23) {
            return Response::json(['status' => 'error', 'message' => 'scheduled_hour must be between 0 and 23.'], 400);
        }
        if ($distance <= 0) {
            return Response::json(['status' => 'error', 'message' => 'distance_miles must be greater than zero.'], 400);
        }

        return Response::json([
            'status' => 'unavailable',
            'message' => 'Two-stage prediction is not available because no trained classifier, duration regressor, or explanation artifact is installed.',
            'required_artifacts' => [
                'stage1_delay_classifier.joblib',
                'stage2_duration_regressor.joblib',
                'stage2_feature_metadata.json',
            ],
        ], 503);
    }
}
