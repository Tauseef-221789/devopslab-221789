<?php

declare(strict_types=1);

namespace Tests;

use App\Application;
use App\Config;
use App\Http\Request;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class ApplicationTest extends TestCase
{
    private const DATASET = __DIR__ . '/../../dataset/flight_delay_results.csv';

    /** @param list<string> $origins */
    private function app(string $dataset = self::DATASET, array $origins = ['http://localhost:4200']): Application
    {
        return new Application(new Config($dataset, $origins, '1.2.3'));
    }

    /**
     * @param array<string, string> $headers
     * @return array<string, mixed>
     */
    private function json(string $method, string $uri, array $headers = [], string $body = '', ?Application $app = null): array
    {
        $path = parse_url($uri, PHP_URL_PATH);
        $queryString = parse_url($uri, PHP_URL_QUERY);
        parse_str(is_string($queryString) ? $queryString : '', $parsed);
        $query = [];
        foreach ($parsed as $name => $value) {
            if (is_string($value)) {
                $query[(string) $name] = $value;
            }
        }
        $response = ($app ?? $this->app())->handle(new Request($method, is_string($path) ? $path : '/', $query, $headers, $body));

        return ['status' => $response->status, 'headers' => $response->headers, 'data' => json_decode($response->body, true)];
    }

    public function testHomeAndHealth(): void
    {
        $home = $this->json('GET', '/');
        self::assertSame(200, $home['status']);
        self::assertSame('success', $home['data']['status']);

        $health = $this->json('GET', '/api/health');
        self::assertSame(200, $health['status']);
        self::assertSame('PHP backend is healthy', $health['data']['message']);
        self::assertSame('1.2.3', $health['data']['version']);
        self::assertStringStartsWith('application/json', $health['headers']['Content-Type']);
    }

    public function testHello(): void
    {
        self::assertSame('Hello from PHP Backend!', $this->json('GET', '/api/hello')['data']['message']);
    }

    public function testResultsDefaultsToPaperStyle(): void
    {
        $res = $this->json('GET', '/api/results');
        self::assertSame(200, $res['status']);
        self::assertSame('paper_style', $res['data']['setting']);
        self::assertSame(18, $res['data']['count']);
        self::assertGreaterThanOrEqual(0.9, $res['data']['best']['test_accuracy']);
        self::assertCount(18, $res['data']['results']);
        self::assertIsInt($res['data']['results'][0]['train_rows']);
    }

    public function testResultsFilterByModelIsCaseInsensitive(): void
    {
        $res = $this->json('GET', '/api/results?setting=pre_departure&model=random%20forest');
        self::assertSame(200, $res['status']);
        self::assertSame(3, $res['data']['count']);
        foreach ($res['data']['results'] as $row) {
            self::assertSame('Random Forest', $row['Model']);
        }
    }

    #[DataProvider('unknownFilters')]
    public function testUnknownFiltersReturn404(string $uri): void
    {
        $res = $this->json('GET', $uri);
        self::assertSame(404, $res['status']);
        self::assertSame('error', $res['data']['status']);
    }

    /** @return array<string, array{string}> */
    public static function unknownFilters(): array
    {
        return [
            'unknown model' => ['/api/results?setting=paper_style&model=unknown'],
            'unknown setting' => ['/api/results?setting=nope'],
            'unknown route' => ['/api/nope'],
        ];
    }

    public function testSummaryMatchesResearchPaper(): void
    {
        $res = $this->json('GET', '/api/summary');
        self::assertSame(200, $res['status']);
        self::assertSame(36, $res['data']['experiment_count']);
        self::assertSame(18, $res['data']['paper_style_count']);
        self::assertSame(18, $res['data']['pre_departure_count']);
        self::assertSame('Random Forest', $res['data']['best_paper']['Model']);
        self::assertSame(0.90, $res['data']['published_comparison']['accuracy']);
    }

    public function testModelStatusReportsMissingArtifacts(): void
    {
        $res = $this->json('GET', '/api/model-status');
        self::assertSame('not_available', $res['data']['stage_1_delay_classifier']);
        self::assertSame('not_available', $res['data']['stage_2_duration_regressor']);
    }

    public function testPredictionValidation(): void
    {
        $valid = ['scheduled_hour' => 14, 'distance_miles' => 800, 'carrier' => 'AA', 'origin' => 'JFK', 'destination' => 'LAX'];

        $notJson = $this->json('POST', '/api/predict/staged', [], 'not json');
        self::assertSame(400, $notJson['status']);

        $missing = $this->json('POST', '/api/predict/staged', [], json_encode(['carrier' => 'AA'], JSON_THROW_ON_ERROR));
        self::assertSame(400, $missing['status']);
        self::assertContains('origin', $missing['data']['missing_fields']);

        $nonNumeric = $this->json('POST', '/api/predict/staged', [], json_encode(['scheduled_hour' => 'noon'] + $valid, JSON_THROW_ON_ERROR));
        self::assertSame(400, $nonNumeric['status']);

        $badHour = $this->json('POST', '/api/predict/staged', [], json_encode(['scheduled_hour' => 24] + $valid, JSON_THROW_ON_ERROR));
        self::assertSame('scheduled_hour must be between 0 and 23.', $badHour['data']['message']);

        $badDistance = $this->json('POST', '/api/predict/staged', [], json_encode(['distance_miles' => 0] + $valid, JSON_THROW_ON_ERROR));
        self::assertSame(400, $badDistance['status']);
    }

    public function testValidPredictionIsHonestlyUnavailable(): void
    {
        $body = json_encode(['scheduled_hour' => 14, 'distance_miles' => 800, 'carrier' => 'AA', 'origin' => 'JFK', 'destination' => 'LAX'], JSON_THROW_ON_ERROR);
        $res = $this->json('POST', '/api/predict/staged', ['content-type' => 'application/json'], $body);
        self::assertSame(503, $res['status']);
        self::assertSame('unavailable', $res['data']['status']);
        self::assertContains('stage1_delay_classifier.joblib', $res['data']['required_artifacts']);
    }

    public function testWrongMethodIs405WithAllowHeader(): void
    {
        $res = $this->json('POST', '/api/summary');
        self::assertSame(405, $res['status']);
        self::assertSame('GET', $res['headers']['Allow']);
    }

    public function testMissingDatasetIsAJsonServerError(): void
    {
        $res = $this->json('GET', '/api/summary', app: $this->app('/nonexistent/file.csv'));
        self::assertSame(500, $res['status']);
        self::assertSame('error', $res['data']['status']);
    }

    public function testCorsHeadersForAllowedOrigin(): void
    {
        $res = $this->json('GET', '/api/health', ['origin' => 'http://localhost:4200']);
        self::assertSame('http://localhost:4200', $res['headers']['Access-Control-Allow-Origin']);
        self::assertSame('Origin', $res['headers']['Vary']);
    }

    public function testCorsOmittedForUnknownOrigin(): void
    {
        $res = $this->json('GET', '/api/health', ['origin' => 'http://evil.example']);
        self::assertSame(200, $res['status']);
        self::assertArrayNotHasKey('Access-Control-Allow-Origin', $res['headers']);
    }

    public function testPreflightRequest(): void
    {
        $headers = ['origin' => 'http://localhost:4200', 'access-control-request-method' => 'POST'];
        $response = $this->app()->handle(new Request('OPTIONS', '/api/predict/staged', [], $headers));

        self::assertSame(204, $response->status);
        self::assertSame('', $response->body);
        self::assertSame('http://localhost:4200', $response->headers['Access-Control-Allow-Origin']);
        self::assertStringContainsString('POST', $response->headers['Access-Control-Allow-Methods']);
        self::assertStringContainsString('Content-Type', $response->headers['Access-Control-Allow-Headers']);
    }

    public function testWildcardOrigin(): void
    {
        $res = $this->json('GET', '/api/health', ['origin' => 'http://anything.example'], app: $this->app(origins: ['*']));
        self::assertSame('*', $res['headers']['Access-Control-Allow-Origin']);
    }
}
