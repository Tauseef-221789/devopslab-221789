# Flight Delay Benchmark — Angular + PHP, Docker, CI/CD and AWS

Research dashboard for the flight-delay benchmark paper. An **Angular** frontend shows results that a
**PHP** REST API serves from the research dataset; everything is containerised, tested end-to-end in
GitHub Actions and deployed to **AWS EC2**.

**Live:** http://16.176.191.210/ · API http://16.176.191.210/api/health ·
**Repository:** https://github.com/Tauseef-221789/devopslab-221789

```
Browser ──► Angular (nginx :4200) ──── /api proxy (server) ────┐
   │                                                           ▼
   └──── cross-origin + CORS (localhost) ───────────────► PHP API (Apache :5000) ──► dataset/flight_delay_results.csv
```

## Repository layout

| Path | Contents |
| --- | --- |
| `dataset/` | Research dataset (`flight_delay_results.csv`) + data dictionary |
| `backend/` | PHP 8 REST API, Composer, PHPUnit, its own `Dockerfile` and `.dockerignore` |
| `frontend/` | Angular 17 app, ESLint, its own `Dockerfile` and `.dockerignore` |
| `e2e/` | Playwright end-to-end tests (API + CORS + browser flows) |
| `compose.yaml`, `.env.example` | One-command stack with a bridge network |
| `deploy/ec2/` | Production compose file, EC2 user data and the AWS guide |
| `.github/workflows/` | `backend-ci.yml`, `frontend-ci.yml`, `integration-e2e.yml` |
| `docs/evidence/` | `docker compose ps` output and UI screenshots |
| `paper/` | The research paper |

## Run it locally

```bash
cp .env.example .env          # optional: every value has a default
docker compose up --build -d  # builds both images and starts the stack
docker compose ps
```

Dashboard http://localhost:4200 · API http://localhost:5000/api/health. Stop with `docker compose down`.

Without Docker: `cd backend && composer install && php -S localhost:5000 -t public public/index.php`
and `cd frontend && npm ci && npm start`.

## The four modules

### 1 · Git, dataset and separate CI
* Dataset in [`dataset/`](dataset/), history on feature branches (`feature/repo-structure`, `feature/php-backend`,
  `feature/frontend-ci`, `feature/docker-compose`, `feature/integration-e2e`, `feature/aws-deploy`) merged into `main` with `--no-ff`.
* [`backend-ci.yml`](.github/workflows/backend-ci.yml): PHP 8.2/8.3/8.4 · `composer validate` · lint · **PHPUnit** (21 tests).
* [`frontend-ci.yml`](.github/workflows/frontend-ci.yml): Node 20/22 · `npm ci` · **ESLint** · production **build**.
* The two pipelines are path-filtered and share nothing, so each runs on its own.

### 2 · Docker and Compose
* [`backend/Dockerfile`](backend/Dockerfile) (composer stage → `php:8.3-apache`) and [`frontend/Dockerfile`](frontend/Dockerfile)
  (node build → nginx), each with its own `.dockerignore`.
* Semantic image tags from [`VERSION`](VERSION): `1.0.0`, `1.0`, `latest`, `sha-xxxxxxx` (GHCR); `flight-delay/backend:1.0.0` locally.
* [`compose.yaml`](compose.yaml): one command, explicit **bridge** network, healthchecks, `.env`-driven ports/CORS/API URL.
* Evidence: [`docs/evidence/docker-compose-ps.txt`](docs/evidence/docker-compose-ps.txt).

### 3 · Integration and combined E2E
* REST API with CORS (`CORS_ALLOWED_ORIGINS`, preflight, `Vary: Origin`); Angular reads `assets/config.json` at start so
  the same image calls the API cross-origin on localhost or via the nginx `/api` proxy on a server.
* [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) starts the stack and runs 15 Playwright tests: research flow
  (live PHP data, setting switch), user flow (validation error, honest "unavailable"), CORS and failure handling.
* **Gate:** `publish` needs `e2e`; `deploy` needs `publish`. A failing E2E blocks images and deployment.
* Evidence: `docs/evidence/ui-*.png`, the `e2e-report` artifact of each run and [`docs/evidence/ci-runs.md`](docs/evidence/ci-runs.md).

### 4 · AWS EC2
* Ubuntu 24.04 `t3.micro` in `ap-southeast-2`, Docker + Compose installed by user data, Elastic IP, IMDSv2.
* Security group: **only 80/tcp** inbound; no SSH, backend not published. See [`deploy/ec2/README.md`](deploy/ec2/README.md).
* Live proof: [`docs/evidence/live-aws-dashboard.png`](docs/evidence/live-aws-dashboard.png). The instance pulls the published images itself (no SSH key in GitHub); the `deploy` job verifies the rollout and smoke-tests the live site.

## API

See [`backend/README.md`](backend/README.md). `GET /api/health · /api/summary · /api/results?setting= · /api/model-status`, `POST /api/predict/staged`.

## Limits (what this does and does not prove)

* A green pipeline shows the code builds, the tests pass and the stack works end to end; it is not evidence of model accuracy.
* No raw flight records or trained models are included, so `/api/predict/staged` validates input and answers `503 unavailable`.
* One small instance, plain HTTP, no auto-scaling: suitable for a course project, not production traffic.
