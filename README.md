# Flight Delay Classification Without Post-Departure Information — reproducible study and deployed system

## Quick links for grading

> The live site is plain **HTTP**. If a phone browser switches to `https://` and shows an error, type `http://` yourself.

| What | Link |
| --- | --- |
| **Live app (Angular dashboard, AWS EC2)** | http://16.176.191.210/ |
| **Health URL (PHP API)** | http://16.176.191.210/api/health |
| Workflow page: Backend CI | https://github.com/Tauseef-221789/devopslab-221789/actions/workflows/backend-ci.yml |
| Workflow page: Frontend CI | https://github.com/Tauseef-221789/devopslab-221789/actions/workflows/frontend-ci.yml |
| Workflow page: Integration E2E and Deploy | https://github.com/Tauseef-221789/devopslab-221789/actions/workflows/integration-e2e.yml |
| Green run on `main`: Backend CI (run 50268759771) | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759771 |
| Green run on `main`: Frontend CI (run 50268759544) | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759544 |
| Green run on `main`: Integration E2E and Deploy (run 50272088839) | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50272088839 |
| **Paper (PDF)** | https://github.com/Tauseef-221789/devopslab-221789/blob/main/paper/Journal_Manuscript.pdf |
| Paper source folder (LaTeX, tables, figures, build scripts) | https://github.com/Tauseef-221789/devopslab-221789/tree/main/paper |
| Repository | https://github.com/Tauseef-221789/devopslab-221789 |

Contents: [1 Research contribution and dataset](#1-research-contribution-and-dataset) ·
[2 Architecture](#2-architecture) · [3 Local and Compose guide](#3-local-and-compose-guide) ·
[4 CI/CD evidence](#4-cicd-evidence) · [5 AWS and Ansible proof](#5-aws-and-ansible-proof) ·
[6 Paper and target journal](#6-paper-and-target-journal)

---

## 1. Research contribution and dataset

**What the study did.** It re-examines the flight-delay classifier of AlBassam and AlShahrani, "Flight delay
prediction: Evaluating machine learning algorithms for enhanced accuracy", *PLoS ONE* 20(12): e0335141, 2025
([doi 10.1371/journal.pone.0335141](https://doi.org/10.1371/journal.pone.0335141)). That paper reports accuracy
0.90 and MCC 0.74 for a three-class arrival-delay problem (small < 15 min, medium 15-44 min, large >= 45 min), but
its 25 inputs include the arrival delay, the delay-cause minutes and other quantities that are only known during or
after the flight. This study asks how much of that accuracy survives when the inputs are limited to what is known
before departure, and whether a model trained that way beats trivial rules.

**Data.** US Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance monthly files for
January, April, July and October of 2018-2022: 20 months, 10,766,193 records (318,701 cancelled and 24,801 diverted
flights are excluded, leaving 10,422,691 completed flights). From these, a fixed random sample of 20,000 completed
flights per month gives a **400,000-flight working sample** (class shares small / medium / large:
0.8361 / 0.0915 / 0.0725). Source: `reports/data_summary.json`.

**The four stages** (design and every decision in `reports/decisions.md`, D1-D27):

1. **Reproduction.** The baseline's protocol (random stratified 80/20 split of 37,500 flights, 5 seeds; six models x
   three resamplers) with its inputs as listed, and again without the arrival delay.
2. **Pre-departure comparison.** Schedule-only inputs, rolling-origin time-ordered splits (6 test months,
   2021-07 to 2022-10; training window of the 8 months before each test month; 30,000 training flights), compared
   with a majority-class rule and a departure-hour rule. Primary metric: macro-F1.
3. **Improvement.** Historical delay rates (by airport, carrier, route, departure hour) computed from the training
   window only, plus gradient boosting. A configuration counts as better only if its mean gain exceeds the
   split-to-split standard deviation **and** the 95% day-block bootstrap interval excludes zero (decision D16, fixed
   before the runs).
4. **Leakage ladder.** The baseline's best configuration (Random Forest + random oversampling) is re-run as
   inputs are removed in groups, L0 to L4, under random and time-ordered splits.

**Key results** (sources: `reports/stage1_reproduction.json`, `stage2_comparison.json`, `stage3_improvement.json`,
`stage4_ladder.json`):

| Finding | Value |
| --- | --- |
| Baseline's listed inputs (L0), Decision Tree and Random Forest, random 80/20, 5 seeds | accuracy 1.000 |
| Same, without arrival delay (L1), Random Forest + ROS | accuracy 0.996 (0.9956) |
| Ladder rung L2 (no arrival delay, no delay-cause minutes; departure delay kept), RF + ROS, random split | accuracy 0.921, MCC 0.746 |
| Ladder rung L2, RF + ROS, time-ordered splits | accuracy 0.910, MCC 0.750 |
| Baseline's reported figures for comparison | accuracy 0.90, MCC 0.74 |
| Ladder rung L4 (schedule-only), RF + ROS, time-ordered | macro-F1 0.321, MCC 0.031 |
| Stage 2, schedule-only, selected RF + SMOTE, macro-F1 (mean ± SD over 6 splits) | 0.349 ± 0.023 |
| Majority-class rule / departure-hour rule, same splits | 0.295 / 0.326 |
| Stage 3, gradient boosting + historical delay rates, macro-F1 | 0.366 ± 0.021 |
| Stage 3 pooled paired gain over the Stage 2 selection (95% day-block bootstrap) | 0.010 [0.004, 0.017] |

**Reading the results.** The baseline's 0.90 / 0.74 is reproduced almost exactly at ladder rung L2, which still
contains the departure delay, the actual times and the taxi times. The baseline's headline accuracy therefore
depends on information that does not exist when a flight is scheduled. With schedule-only inputs the best model
reaches macro-F1 0.349, about 0.054 above the majority-class rule and 0.023 above the one-feature departure-hour
rule. Stage 3 raises the mean to 0.366, but the mean per-split gain (0.017) is smaller than the Stage 2 split SD
(0.023), so criterion (a) of the pre-set rule fails and Stage 3 is reported as **not better**, even though the pooled
bootstrap interval (criterion b) excludes zero.

**Limits.**
- The working sample is 400,000 flights from 20 sampled months, not the full 60 months; 30,000 flights train each
  model.
- SVC is trained on a subsample (10,000 flights in Stage 1, 5,000 in Stage 2, decisions D22 and D25), so its
  numbers are a lower bound for that model.
- The baseline does not define `PrevFlightDelay` or its categorical encoding; our readings are decisions D19 and
  D11.
- The schedule-only models are only slightly better than a one-feature rule; this study does not produce a
  usable pre-departure delay predictor.
- Fit times in Stages 1 and 2 are inflated by CPU oversubscription (D24, D26) and are indicative only.

**The CSV served by the API.** `dataset/flight_delay_results.csv` (36 rows) is generated from this study's result
files by `python research/export_dashboard_csv.py`: `paper_style` = Stage 1 with the baseline's inputs as listed,
`pre_departure` = Stage 2 (schedule-only, time-ordered). The earlier version of the file, of unknown origin, was
replaced (decision D1); column meanings are in `dataset/README.md`.

---

## 2. Architecture

The deployed application is a results dashboard: an **Angular** frontend (nginx) and a **PHP 8.3** REST API
(Apache) that serves the 36-row CSV. No model is deployed; `POST /api/predict/staged` validates input and answers
`503 unavailable`. The research runs offline in Python and does not touch the deployed stack.

```
Browser ──► Angular (nginx :4200) ──── /api proxy (server) ────┐
   │                                                           ▼
   └──── cross-origin + CORS (localhost) ───────────────► PHP API (Apache :5000) ──► dataset/flight_delay_results.csv
```

**Research pipeline:** `scripts/` (download, drivers) → `research/` (data preparation, four stages, analysis) →
`reports/` (JSON results, decision log, logs) → `paper/` (table and figure generators, LaTeX source, PDF).

| Path | Contents |
| --- | --- |
| `dataset/` | Pre-existing results CSV served by the API + data dictionary |
| `backend/` | PHP 8 REST API, Composer, PHPUnit, own `Dockerfile` and `.dockerignore` |
| `frontend/` | Angular 17 app, ESLint, own `Dockerfile` and `.dockerignore` |
| `e2e/` | Playwright end-to-end tests (API + CORS + browser flows) |
| `compose.yaml`, `.env.example` | One-command stack with a bridge network |
| `deploy/ec2/` | Production compose file, EC2 user data and the AWS guide |
| `.github/workflows/` | `backend-ci.yml`, `frontend-ci.yml`, `integration-e2e.yml` |
| `scripts/` | `download_bts.sh`, `supervise.sh` (crash-safe stage driver) and helpers |
| `research/` | `prepare_data.py`, `run_stages.py`, `analyze.py`, `extra_analyses.py`, `common.py` |
| `reports/` | `decisions.md`, result JSON files, logs, `software_facts.md` |
| `data/` | `raw/` BTS downloads and `processed/` sample (not committed) |
| `paper/` | LaTeX manuscript, generated tables and figures, build scripts (see `paper/README.md`) |
| `docs/evidence/` | `docker compose ps` output, UI and live-site screenshots, CI run list |

**Live API endpoints** (they return the pre-existing CSV, not this study's results):

| What | Link |
| --- | --- |
| Health, PHP version, build | http://16.176.191.210/api/health |
| Hello check | http://16.176.191.210/api/hello |
| Summary (36 experiments) | http://16.176.191.210/api/summary |
| Results: published-style features (18) | http://16.176.191.210/api/results?setting=paper_style |
| Results: pre-departure (18) | http://16.176.191.210/api/results?setting=pre_departure |
| Results filtered by model | http://16.176.191.210/api/results?setting=paper_style&model=svc |
| Model status (no trained artifacts) | http://16.176.191.210/api/model-status |
| Runtime config the frontend loads | http://16.176.191.210/assets/config.json |
| Unknown route (JSON 404) | http://16.176.191.210/api/nope |

More detail: [`backend/README.md`](backend/README.md).

---

## 3. Local and Compose guide

### Run the application

```bash
cp .env.example .env          # optional: every value has a default
docker compose up --build -d  # builds both images and starts the stack
docker compose ps
```

Dashboard http://localhost:4200 · API http://localhost:5000/api/health. Stop with `docker compose down`.

Without Docker: `cd backend && composer install && php -S localhost:5000 -t public public/index.php`
and `cd frontend && npm ci && npm start`.

`compose.yaml` defines two services on the explicit bridge network `flight-delay-net`, with healthchecks, a
`depends_on: service_healthy` link from the frontend to the backend, and ports and CORS set from `.env`. The
backend container is read-only with all capabilities dropped except SETUID and SETGID. Neither image sets a
`USER`: the Apache and nginx master processes start as root and serve requests as `www-data` and `nginx`. Recorded
local output: [`docs/evidence/docker-compose-ps.txt`](docs/evidence/docker-compose-ps.txt).

### Reproduce the research results

Python dependencies: scikit-learn 1.9.1, imbalanced-learn 0.14.2, pandas 3.1.1, numpy 2.4.6, pyarrow, matplotlib,
joblib. Run everything from the repository root.

```bash
# 1. Data: 20 monthly BTS files (about 540 MB, not committed) and the 400,000-flight sample
bash scripts/download_bts.sh data/raw
python research/prepare_data.py

# 2. Stage 1 (reproduction)
python research/run_stages.py stage1

# 3. Stages 2-4, analysis, learning curve, importance, KNN diagnostic, with a memory watchdog
bash scripts/supervise.sh
#    or, step by step:
#      SVC_ROWS=5000 python research/run_stages.py stage2   # SVC on 5,000 flights, as supervise.sh does
#      python research/analyze.py stage2           # writes reports/stage2_selected.json, needed by stage 3
#      python research/run_stages.py stage3
#      python research/run_stages.py stage4
#      python research/analyze.py all
#      python research/extra_analyses.py learning RF SMOTE pre
#      python research/extra_analyses.py importance RF SMOTE pre

# 4. Tables, figures and the paper
python paper/make_tables.py
python paper/make_figures.py
cd paper && latexmk -pdf main.tex && cp main.pdf Journal_Manuscript.pdf
```

Notes:
- `scripts/supervise.sh` starts at Stage 2 and sets `SVC_ROWS=5000` for it (decision D25); run Stage 1 first with
  the default SVC size of 10,000. Every stage is checkpointed, so a rerun skips finished jobs; the supervisor
  restarts a step with one worker fewer if available memory drops below 600 MB.
- Number of parallel workers: environment variable `N_JOBS` (default 4).
- All stochastic steps use seed 2026 (split r uses 2026 + r).
- **Run time:** about 8 hours in total on a 4-core laptop. The SVC fits dominate; the full run is not part of any
  CI pipeline.
- Results are written to `reports/`; the final model for the learning curve and importance is recorded in
  `reports/final_model.txt` (RF + SMOTE on schedule-only inputs, because no Stage 3 configuration passed the rule).

### Tests

- Backend: `cd backend && composer install && vendor/bin/phpunit` (38 tests executed).
- End to end: `docker compose up --build -d --wait`, then `cd e2e && npm ci && npx playwright install chromium && npx playwright test` (15 tests executed).

---

## 4. CI/CD evidence

Three separate GitHub Actions workflows in [`.github/workflows/`](.github/workflows/). All three set
`permissions: contents: read`, cancel superseded runs of the same ref and can be started by hand.

| Workflow | Triggers and path filter | Steps |
| --- | --- | --- |
| [`backend-ci.yml`](.github/workflows/backend-ci.yml) | push to `main` and `feature/**`, pull request to `main`; only for `backend/**`, `dataset/**`, the workflow file | PHP 8.2 / 8.3 / 8.4 matrix: `composer validate --strict` → `composer install` → `composer lint` (`php -l`) → PHPStan level 8 → PHPUnit (38 tests executed, 747 assertions) → upload JUnit report |
| [`frontend-ci.yml`](.github/workflows/frontend-ci.yml) | same events; only for `frontend/**`, the workflow file | Node 20 / 22 matrix: `npm ci` → ESLint (`ng lint`) → production build → check `index.html` → upload `frontend-dist` (Node 22) |
| [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) | push to `main` and `feature/**`, pull request to `main`; **no path filter** | `e2e` → `publish` → `deploy`, below |

**The gate.** `e2e` starts the stack with `docker compose up --wait` and runs 19 Playwright tests (research flow,
account flow: register, sign in, session restore, sign out, sign in again; user flow with validation error and the honest "unavailable" answer, CORS, failure handling). `publish` needs `e2e`
and runs only on a push to `main`: it builds and pushes the images to GHCR with the tags `1.0.0`, `1.0`, `latest`
and `sha-<short>`. `deploy` needs `publish`: it polls `/api/health` until the live build matches the one just
published, then smoke-tests the live site (home page, runtime config, 36-experiment summary, 18-row filter, HTTP 400
for a malformed prediction request). A failing E2E run therefore blocks both publishing and deployment.

**Green runs on `main`** (all measured with the GitHub CLI on 2026-12-21):

| Workflow | Run | Commit | Created (UTC) |
| --- | --- | --- | --- |
| Backend CI | [50268759771](https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759771) | e27f547 | 2026-12-18 09:42 |
| Frontend CI | [50268759544](https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759544) | e27f547 | 2026-12-18 09:42 |
| Integration E2E and Deploy | [50272088839](https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50272088839) | d514f74 | 2026-12-18 10:03 |

Backend CI jobs took about 14-15 s per PHP version; Frontend CI took 84 s (Node 20) and 81 s (Node 22). The
whole Integration run took 338 s from start to end; its deploy job took 174 s, and an earlier run (50270432727)
112 s.

**Path-filter isolation.** Commit d98daf1 (only `frontend/**` changed) started only Frontend CI; commit d514f74
(only `README.md` and `docs/VIVA.md` changed) started only Integration E2E; the merge e27f547 started all three.
Limit: every recorded run is green, so isolation is shown by construction (separate workflow files, no `needs:`
across them), not by a recorded red run. The study's work was merged through pull requests (feature → `develop` → `main`), and the checks of the pull
request into `main` ran before the merge.

**Absent, stated plainly:**
- Backend CI runs PHPStan at level 8 (no baseline); frontend CI runs a type check and 58 Karma/Jasmine unit tests in
  headless Chrome and uploads coverage.
- No code-style check (phpcs), no Composer or `npm audit`, no image vulnerability scan, no rollback step.
- The research experiments are not run by any pipeline.

**Screenshots and evidence files**

| Evidence | Link |
| --- | --- |
| `docker compose ps` output | [docs/evidence/docker-compose-ps.txt](docs/evidence/docker-compose-ps.txt) |
| UI: live PHP data | [docs/evidence/ui-01-dashboard-live-php-data.png](docs/evidence/ui-01-dashboard-live-php-data.png) |
| UI: pre-departure setting | [docs/evidence/ui-02-pre-departure-setting.png](docs/evidence/ui-02-pre-departure-setting.png) |
| UI: user flow, validation error | [docs/evidence/ui-03-user-flow-validation-error.png](docs/evidence/ui-03-user-flow-validation-error.png) |
| UI: user flow, "unavailable" | [docs/evidence/ui-04-user-flow-unavailable.png](docs/evidence/ui-04-user-flow-unavailable.png) |
| UI: backend down, graceful error | [docs/evidence/ui-05-backend-down.png](docs/evidence/ui-05-backend-down.png) |
| Live dashboard on AWS | [docs/evidence/live-aws-dashboard.png](docs/evidence/live-aws-dashboard.png) |
| Live API health JSON (build `1.0.0+e27f547`, older than the current build) | [docs/evidence/live-api-health.json](docs/evidence/live-api-health.json) |
| Green runs list (points at commit e27f547) | [docs/evidence/ci-runs.md](docs/evidence/ci-runs.md) |
| Screenshots of the three green pipeline runs on `main` (commit 3bec4da) | [`ci-backend-main.png`](docs/evidence/ci-backend-main.png), [`ci-frontend-main.png`](docs/evidence/ci-frontend-main.png), [`ci-integration-e2e-main.png`](docs/evidence/ci-integration-e2e-main.png) |
| Live dashboard serving this study's results (version 1.0.0+3bec4da) | [`live-dashboard-study-results.png`](docs/evidence/live-dashboard-study-results.png) |

**Container images (GHCR, public).** Download sizes of the `latest` tags, measured 2026-12-21 from the registry:
backend 177.3 MiB (26 layers), frontend 20.7 MiB (12 layers). Local uncompressed sizes recorded in
`docs/evidence/docker-compose-ps.txt`: 747 MB and 75.6 MB.

| Image | Link |
| --- | --- |
| Backend `:1.0.0 :1.0 :latest :sha-…` | https://github.com/users/Tauseef-221789/packages/container/package/devopslab-221789-backend |
| Frontend `:1.0.0 :1.0 :latest :sha-…` | https://github.com/users/Tauseef-221789/packages/container/package/devopslab-221789-frontend |
| `docker pull` | `ghcr.io/tauseef-221789/devopslab-221789-backend:1.0.0` · `ghcr.io/tauseef-221789/devopslab-221789-frontend:1.0.0` |

**More repository links**

| What | Link |
| --- | --- |
| All pipeline runs | https://github.com/Tauseef-221789/devopslab-221789/actions |
| Workflow file: backend-ci.yml | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.github/workflows/backend-ci.yml |
| Workflow file: frontend-ci.yml | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.github/workflows/frontend-ci.yml |
| Workflow file: integration-e2e.yml | https://github.com/Tauseef-221789/devopslab-221789/blob/main/.github/workflows/integration-e2e.yml |
| PHP backend / Dockerfile / .dockerignore | https://github.com/Tauseef-221789/devopslab-221789/tree/main/backend · [Dockerfile](https://github.com/Tauseef-221789/devopslab-221789/blob/main/backend/Dockerfile) · [.dockerignore](https://github.com/Tauseef-221789/devopslab-221789/blob/main/backend/.dockerignore) |
| PHPUnit tests | https://github.com/Tauseef-221789/devopslab-221789/tree/main/backend/tests |
| Angular frontend / Dockerfile / .dockerignore | https://github.com/Tauseef-221789/devopslab-221789/tree/main/frontend · [Dockerfile](https://github.com/Tauseef-221789/devopslab-221789/blob/main/frontend/Dockerfile) · [.dockerignore](https://github.com/Tauseef-221789/devopslab-221789/blob/main/frontend/.dockerignore) |
| compose.yaml / .env.example | https://github.com/Tauseef-221789/devopslab-221789/blob/main/compose.yaml · [.env.example](https://github.com/Tauseef-221789/devopslab-221789/blob/main/.env.example) |
| E2E tests (Playwright) | https://github.com/Tauseef-221789/devopslab-221789/tree/main/e2e/tests |
| Dataset folder / CSV | https://github.com/Tauseef-221789/devopslab-221789/tree/main/dataset · [CSV](https://github.com/Tauseef-221789/devopslab-221789/blob/main/dataset/flight_delay_results.csv) |
| Branches / branch graph / commits | https://github.com/Tauseef-221789/devopslab-221789/branches · [network](https://github.com/Tauseef-221789/devopslab-221789/network) · [commits](https://github.com/Tauseef-221789/devopslab-221789/commits/main) |
| Release tag `v1.0.0` (a tag; no GitHub Release object) | https://github.com/Tauseef-221789/devopslab-221789/releases/tag/v1.0.0 |
| Viva guide | https://github.com/Tauseef-221789/devopslab-221789/blob/main/docs/VIVA.md |

---

## 5. AWS and Ansible proof

**AWS.** These facts come from the repository's deployment records
([`deploy/ec2/README.md`](deploy/ec2/README.md), [`deploy/ec2/user-data.sh`](deploy/ec2/user-data.sh)); the AWS
console was not inspected for this README, and no console screenshot exists in the repository ("to be added by
owner"). The live responses below confirm only that a host answers on the address and runs the expected build.

| Item | Value |
| --- | --- |
| Region | `ap-southeast-2` (Sydney) |
| Instance | `t3.micro`, Ubuntu 24.04 LTS, 12 GiB gp3, IMDSv2 required (`i-04022f8a231cfac25`) |
| Address | Elastic IP `16.176.191.210` |
| Security group `flight-delay-web` (`sg-085ac3f11571b7843`) | inbound **80/tcp only** from `0.0.0.0/0`; no SSH, port 5000 not published |
| Transport | HTTP only, no TLS |
| Production compose | [`deploy/ec2/compose.yaml`](deploy/ec2/compose.yaml): only the frontend publishes a port (80); nginx proxies `/api/` to the backend |

**Pull-based deploy.** The instance pulls; the pipeline does not push. User data installs Docker and the Compose
plugin and a systemd timer that, every 5 minutes, downloads the production compose file, runs `docker compose pull`
and `up -d --wait`. GitHub holds no SSH key and no AWS credentials. The `deploy` job only waits for the new build to
appear on the live health URL and smoke-tests it, so its duration includes up to 5 minutes of timer delay.

**Measured values** (GitHub Actions API and `curl`, 2026-12-21):

| Measurement | Value |
| --- | --- |
| Deploy job, run 50272088839 (commit d514f74) | 174 s |
| Deploy job, run 50270432727 (commit d6e9bec) | 112 s |
| Live build (health body, 2026-12-21) | `1.0.0+d514f74`, PHP 8.3.38 |
| `GET /api/health`, 20 sequential requests | median 399.0 ms, min 377.4 ms, max 429.4 ms |
| `GET /api/summary`, 20 sequential requests | median 409.5 ms, min 379.1 ms, max 590.5 ms |

The API times are total request times from one client host with a new TCP connection per request. They are
dominated by the network round trip and are not server processing time; the client's location is not recorded.
Health check: http://16.176.191.210/api/health.

**Ansible.** `ansible/inventory.ini` targets both running containers (`flight-delay-backend`,
`flight-delay-frontend`) through `docker exec`, and `ansible/install_monitoring.yml` installs and verifies `htop` in
both with the `raw` module (the containers have no Python). The combined pipeline runs the playbook twice and fails
unless the second run reports `changed=0`; both logs are uploaded as the `ansible-logs` artifact. Evidence from
run 50883966219: first run `changed=1` on each container (htop 3.4.1 backend, 3.3.0 frontend), second run
`changed=0` ([`docs/evidence/ansible-run1-ci.txt`](docs/evidence/ansible-run1-ci.txt),
[`docs/evidence/ansible-run2-ci.txt`](docs/evidence/ansible-run2-ci.txt)). The production containers are hardened
(read-only backend file system, all capabilities dropped), so the pipeline recreates them without that hardening
before running Ansible (`ansible/compose.ci-monitoring.yaml`); the playbook has not been run on the EC2 host. See
`ansible/README.md`.

**Limits.** One small instance, plain HTTP, no auto-scaling or rollback: suitable for a course project, not for
production traffic. A green pipeline shows that the code builds, the tests pass and the stack works end to end; it
is not evidence of model accuracy. The deployed application serves the pre-existing CSV and no model.

---

## 6. Paper and target journal

- Author: Tauseef Ahmad (221789), Department of Creative Technology, Air University, Islamabad, Pakistan (221789@students.au.edu.pk).
- Paper, version 2.0 (PDF): https://github.com/Tauseef-221789/devopslab-221789/blob/main/paper/Journal_Manuscript.pdf
  (also saved as `paper/Journal_Manuscript_v2.pdf`; supplement in `paper/supplement/`)
- Version 1 of the paper is kept unchanged in [`paper/archive/v1/`](paper/archive/v1/).
- LaTeX source: https://github.com/Tauseef-221789/devopslab-221789/blob/main/paper/main.tex (sections in
  [`paper/sections/`](paper/sections/), build instructions in [`paper/README.md`](paper/README.md))
- **Target journal: IEEE Access**, written in the IEEEtran journal template (`\documentclass[journal]{IEEEtran}`).

The manuscript reports the four stages above, the leakage ladder and the limits, and describes the delivery pipeline;
departures from the decision log and deployment details are in the supplement. To regenerate it, follow "Reproduce the research
results" in section 3.
