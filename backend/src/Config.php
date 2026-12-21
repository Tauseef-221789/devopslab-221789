<?php

declare(strict_types=1);

namespace App;

/** Runtime configuration. Everything comes from environment variables so the same image runs anywhere. */
final class Config
{
    /** SQLite file holding accounts and sessions (USERS_DB_PATH). */
    public readonly string $usersDbPath;

    /**
     * @param list<string> $allowedOrigins Browser origins allowed by CORS ("*" allows any).
     */
    public function __construct(
        public readonly string $datasetPath,
        public readonly array $allowedOrigins,
        public readonly string $version,
        ?string $usersDbPath = null,
    ) {
        $this->usersDbPath = $usersDbPath ?? sys_get_temp_dir() . '/flight-delay-users.sqlite';
    }

    public static function fromEnv(): self
    {
        $origins = getenv('CORS_ALLOWED_ORIGINS');
        if ($origins === false || trim($origins) === '') {
            $origins = 'http://localhost:4200,http://127.0.0.1:4200';
        }

        $dataset = getenv('DATASET_PATH');
        if ($dataset === false || $dataset === '') {
            $dataset = dirname(__DIR__, 2) . '/dataset/flight_delay_results.csv';
        }

        $usersDb = getenv('USERS_DB_PATH');
        if ($usersDb === false || $usersDb === '') {
            $usersDb = dirname(__DIR__) . '/var/users.sqlite';
        }

        $version = getenv('APP_VERSION');

        return new self(
            $dataset,
            array_values(array_filter(array_map('trim', explode(',', $origins)), static fn (string $o): bool => $o !== '')),
            $version === false || $version === '' ? 'dev' : $version,
            $usersDb,
        );
    }
}
