# PHP backend

Dependency-free PHP 8.2+ REST API (PSR-4 autoloading, Composer, PHPUnit) that serves the
research results from [`../dataset/`](../dataset/flight_delay_results.csv).

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Welcome message |
| GET | `/api/health` | Liveness probe (also reports `version`) |
| GET | `/api/hello` | Connectivity check used by the lab |
| GET | `/api/results?setting=paper_style\|pre_departure&model=` | Benchmark rows, best run and average accuracy |
| GET | `/api/summary` | Counts, best run per setting and the published comparison |
| GET | `/api/model-status` | Which trained artifacts exist (none do) |
| POST | `/api/predict/staged` | Validates a flight and answers `503 unavailable` honestly |

CORS is controlled by `CORS_ALLOWED_ORIGINS` (comma separated, default `http://localhost:4200,http://127.0.0.1:4200`);
the CSV location by `DATASET_PATH`; the reported version by `APP_VERSION`.

```bash
cd backend
composer install
composer test                 # PHPUnit
composer lint                 # php -l on every file
php -S 0.0.0.0:5000 -t public public/index.php   # local dev server
```
