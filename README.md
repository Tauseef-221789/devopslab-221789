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

## Quick links (open these on a phone)

> The live site is plain **HTTP**. If a phone browser switches to `https://` and shows an error, type `http://` yourself.

### Live application (AWS EC2, Sydney)

| What | Link |
| --- | --- |
| **Frontend (Angular dashboard)** | http://16.176.191.210/ |
| **Backend (PHP API) home** | http://16.176.191.210/api/health |
| Health + PHP version + build | http://16.176.191.210/api/health |
| Hello check | http://16.176.191.210/api/hello |
| Summary (36 experiments) | http://16.176.191.210/api/summary |
| Results: published-style features (18) | http://16.176.191.210/api/results?setting=paper_style |
| Results: pre-departure (18) | http://16.176.191.210/api/results?setting=pre_departure |
| Results filtered by model | http://16.176.191.210/api/results?setting=paper_style&model=svc |
| Model status | http://16.176.191.210/api/model-status |
| Runtime config the frontend loads | http://16.176.191.210/assets/config.json |
| Unknown route (JSON 404) | http://16.176.191.210/api/nope |

`POST http://16.176.191.210/api/predict/staged` validates a flight (400 on bad input, 503 "unavailable" for a valid one); use the form at the bottom of the dashboard to try it.

### GitHub

| What | Link |
| --- | --- |
| **Repository** | https://github.com/Tauseef-221789/devopslab-221789 |
| All pipeline runs | https://github.com/Tauseef-221789/devopslab-221789/actions |
| **Module 1** — Backend CI (PHP / Composer / PHPUnit) | https://github.com/Tauseef-221789/devopslab-221789/actions/workflows/backend-ci.yml |
| **Module 1** — Frontend CI (Node / Lint / Build) | https://github.com/Tauseef-221789/devopslab-221789/actions/workflows/frontend-ci.yml |
| **Module 3** — Integration E2E (gates publish + deploy) | https://github.com/Tauseef-221789/devopslab-221789/actions/workflows/integration-e2e.yml |
| Green runs on `main` (links + screenshots list) | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/ci-runs.md |
| Workflow file: backend-ci.yml | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.github/workflows/backend-ci.yml |
| Workflow file: frontend-ci.yml | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.github/workflows/frontend-ci.yml |
| Workflow file: integration-e2e.yml | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.github/workflows/integration-e2e.yml |
| Dataset folder | https://github.com/Tauseef-221789/devopslab-221789/tree/main/dataset |
| Dataset CSV | https://github.com/Tauseef-221789/devopslab-221789/blob/main/dataset/flight_delay_results.csv |
| Branches (clean branching) | https://github.com/Tauseef-221789/devopslab-221789/branches |
| Branch / merge graph | https://github.com/Tauseef-221789/devopslab-221789/network |
| Commit history | https://github.com/Tauseef-221789/devopslab-221789/commits/main |
| Release tag `v1.0.0` | https://github.com/Tauseef-221789/devopslab-221789/releases/tag/v1.0.0 |

### Code

| What | Link |
| --- | --- |
| PHP backend | https://github.com/Tauseef-221789/devopslab-221789/tree/main/backend |
| Backend Dockerfile | https://github.com/Tauseef-221789/devopslab-221789/blob/main/backend/Dockerfile |
| Backend .dockerignore | https://github.com/Tauseef-221789/devopslab-221789/blob/main/backend/.dockerignore |
| PHPUnit tests | https://github.com/Tauseef-221789/devopslab-221789/tree/main/backend/tests |
| Angular frontend | https://github.com/Tauseef-221789/devopslab-221789/tree/main/frontend |
| Frontend Dockerfile | https://github.com/Tauseef-221789/devopslab-221789/blob/main/frontend/Dockerfile |
| Frontend .dockerignore | https://github.com/Tauseef-221789/devopslab-221789/blob/main/frontend/.dockerignore |
| **compose.yaml** | https://github.com/Tauseef-221789/devopslab-221789/blob/main/compose.yaml |
| .env.example | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.env.example |
| E2E tests (Playwright) | https://github.com/Tauseef-221789/devopslab-221789/tree/main/e2e/tests |
| EC2 deployment guide | https://github.com/Tauseef-221789/devopslab-221789/blob/main/deploy/ec2/README.md |
| EC2 user data | https://github.com/Tauseef-221789/devopslab-221789/blob/main/deploy/ec2/user-data.sh |
| Production compose (EC2) | https://github.com/Tauseef-221789/devopslab-221789/blob/main/deploy/ec2/compose.yaml |
| Research paper (PDF) | https://github.com/Tauseef-221789/devopslab-221789/blob/main/paper/research-paper.pdf |
| Viva guide | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/VIVA.md |

### Container images (GHCR, public, semantic tags)

| Image | Link |
| --- | --- |
| Backend `:1.0.0 :1.0 :latest :sha-…` | https://github.com/users/Tauseef-221789/packages/container/package/devopslab-221789-backend |
| Frontend `:1.0.0 :1.0 :latest :sha-…` | https://github.com/users/Tauseef-221789/packages/container/package/devopslab-221789-frontend |
| `docker pull` | `ghcr.io/tauseef-221789/devopslab-221789-backend:1.0.0` · `ghcr.io/tauseef-221789/devopslab-221789-frontend:1.0.0` |

### Evidence (screenshots and outputs)

| Module | Evidence | Link |
| --- | --- | --- |
| 2 | `docker compose ps` output | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/docker-compose-ps.txt |
| 3 | UI: live PHP research data | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/ui-01-dashboard-live-php-data.png |
| 3 | UI: pre-departure setting | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/ui-02-pre-departure-setting.png |
| 3 | UI: user flow, validation error | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/ui-03-user-flow-validation-error.png |
| 3 | UI: user flow, honest "unavailable" | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/ui-04-user-flow-unavailable.png |
| 3 | UI: backend down, graceful error | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/ui-05-backend-down.png |
| 4 | Live dashboard on AWS | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/live-aws-dashboard.png |
| 4 | Live API health JSON | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/evidence/live-api-health.json |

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
