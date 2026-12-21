<?php

declare(strict_types=1);

namespace App\Repository;

use RuntimeException;

/** Reads the research benchmark table (dataset/flight_delay_results.csv). */
final class ResultsRepository
{
    private const NUMERIC = [
        'cv_accuracy', 'cv_accuracy_std', 'cv_f1_macro', 'cv_mcc', 'cv_roc_auc',
        'test_accuracy', 'test_precision_macro', 'test_recall_macro', 'test_f1_macro',
        'test_f1_weighted', 'test_mcc', 'test_roc_auc', 'seconds',
    ];

    /** @var list<array<string, mixed>>|null */
    private ?array $rows = null;

    public function __construct(private readonly string $path)
    {
    }

    /** @return list<array<string, mixed>> */
    public function all(): array
    {
        return $this->rows ??= $this->load();
    }

    /** @return list<array<string, mixed>> */
    public function bySetting(string $setting): array
    {
        return array_values(array_filter($this->all(), static fn (array $row): bool => $row['Setting'] === $setting));
    }

    /**
     * Highest test accuracy; the first row wins a tie.
     *
     * @param list<array<string, mixed>> $rows
     * @return array<string, mixed>
     */
    public static function best(array $rows): array
    {
        $best = $rows[0];
        foreach ($rows as $row) {
            if ($row['test_accuracy'] > $best['test_accuracy']) {
                $best = $row;
            }
        }

        return $best;
    }

    /** @return list<array<string, mixed>> */
    private function load(): array
    {
        $handle = @fopen($this->path, 'rb');
        if ($handle === false) {
            throw new RuntimeException('Benchmark dataset is not readable.');
        }

        try {
            $header = fgetcsv($handle, 0, ',', '"', '');
            if (!is_array($header)) {
                throw new RuntimeException('Benchmark dataset is empty.');
            }

            // A null header cell (blank line) is the empty-string key, exactly as array_combine() coerced it before.
            $header = array_map(static fn (?string $name): string => (string) $name, $header);

            $rows = [];
            while (($record = fgetcsv($handle, 0, ',', '"', '')) !== false) {
                if ($record === [null]) {
                    continue; // blank line
                }
                $row = array_combine($header, $record);
                foreach (self::NUMERIC as $field) {
                    $row[$field] = (float) $row[$field];
                }
                $row['train_rows'] = (int) $row['train_rows'];
                $rows[] = $row;
            }
        } finally {
            fclose($handle);
        }

        return $rows;
    }
}
