<?php

declare(strict_types=1);

namespace Tests;

use App\Repository\ResultsRepository;
use PHPUnit\Framework\TestCase;

/** Guards the research dataset itself, so a bad edit to dataset/ fails CI. */
final class DatasetTest extends TestCase
{
    private ResultsRepository $repo;

    protected function setUp(): void
    {
        $this->repo = new ResultsRepository(__DIR__ . '/../../dataset/flight_delay_results.csv');
    }

    public function testShapeOfTheBenchmarkTable(): void
    {
        self::assertCount(36, $this->repo->all());
        self::assertCount(18, $this->repo->bySetting('paper_style'));
        self::assertCount(18, $this->repo->bySetting('pre_departure'));
    }

    public function testMetricsAreProbabilities(): void
    {
        foreach ($this->repo->all() as $row) {
            foreach (['cv_accuracy', 'test_accuracy', 'test_f1_macro', 'test_roc_auc'] as $metric) {
                self::assertGreaterThanOrEqual(0.0, $row[$metric], "{$row['Model']} {$metric}");
                self::assertLessThanOrEqual(1.0, $row[$metric], "{$row['Model']} {$metric}");
            }
            self::assertGreaterThan(0, $row['train_rows']);
        }
    }

    public function testBestPicksTheFirstRowOnATie(): void
    {
        $rows = [['test_accuracy' => 0.5, 'id' => 1], ['test_accuracy' => 0.9, 'id' => 2], ['test_accuracy' => 0.9, 'id' => 3]];
        self::assertSame(2, ResultsRepository::best($rows)['id']);
    }

    public function testUnreadableFileThrows(): void
    {
        $this->expectException(\RuntimeException::class);
        (new ResultsRepository('/nonexistent.csv'))->all();
    }
}
