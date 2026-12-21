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
| POST | `/api/auth/register` | Create an account (`name`, `email`, `password`); `201` with `user` and `token` |
| POST | `/api/auth/login` | Sign in (`email`, `password`); `200` with `user` and a new `token` |
| GET | `/api/auth/me` | Current user for `Authorization: Bearer <token>` |
| POST | `/api/auth/logout` | Revoke the bearer token |

### Accounts

Validation failures answer `422 {"status":"error","message":"Validation failed.","errors":{"<field>":"<message>"}}`
(name 1-80 characters, valid email up to 190 characters, password 8-200 characters). A duplicate email is `409`,
wrong credentials `401 Invalid email or password.`, a missing, invalid, expired or revoked token `401 Not signed in.`
If the accounts database cannot be opened the auth routes answer `503 Accounts are unavailable.`; the results API
keeps working.

Accounts and sessions are stored in SQLite (PDO, prepared statements only). Passwords use `password_hash`; tokens are
32 random bytes (hex), valid for 7 days, and only their SHA-256 is stored. The file is created on first use at
`USERS_DB_PATH` (default `backend/var/users.sqlite`, `/app/data/users.sqlite` in the Docker image, where compose
mounts the `users-data` volume because the container filesystem is read-only). The Apache vhost forwards the
`Authorization` header to PHP with `SetEnvIf`.

CORS is controlled by `CORS_ALLOWED_ORIGINS` (comma separated, default `http://localhost:4200,http://127.0.0.1:4200`);
the CSV location by `DATASET_PATH`; the accounts database by `USERS_DB_PATH`; the reported version by `APP_VERSION`.

```bash
cd backend
composer install
composer test                 # PHPUnit
composer lint                 # php -l on every file
php -S 0.0.0.0:5000 -t public public/index.php   # local dev server
```
