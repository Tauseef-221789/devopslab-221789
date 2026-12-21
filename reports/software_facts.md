# Software facts audit: Tauseef-221789/devopslab-221789

Audit date: 2026-12-21 (UTC). Read-only audit; nothing edited, pushed, run, or deployed. The commands I ran were `gh run list`/`gh run view`/`gh api` reads, `curl` against the live site, anonymous GHCR registry reads, and local `git`/`grep`/`cat`.
Audited revision: `origin/main` = `d514f74` (2026-12-18, "Merge feature/readme-links into main"). The local checkout is on `feature/instructor-revision`. Tracked files at the repo root match main except the paper work. Untracked or ignored working-tree items (`docs/paper/`, `reports/`, `research/`, `scripts/`, `archive/`, `data/`, and a local edit to `.gitignore`) are NOT part of the repository on GitHub and are excluded from every fact below.
Notation: `file:line` is relative to the repo root. "Run N" is a GitHub Actions run id under https://github.com/Tauseef-221789/devopslab-221789/actions/runs/N.

---

## 1. Services, compose, environment

### 1.1 Local stack (`compose.yaml`)
- Project name `flight-delay` (compose.yaml:4). Two services, `backend` and `frontend`.
- backend: built from `./backend` with the extra build context `dataset: ./dataset` (compose.yaml:7-10). Image `${IMAGE_PREFIX:-flight-delay}/backend:${APP_VERSION:-1.0.0}` (compose.yaml:12). Container `flight-delay-backend`. Port `${BACKEND_PORT:-5000}:5000` (compose.yaml:20). `restart: unless-stopped`.
- backend healthcheck: `php -r exit(@file_get_contents('http://127.0.0.1:5000/api/health')...)`, interval 10s, timeout 3s, retries 5, start_period 10s (compose.yaml:23-28).
- backend hardening: `read_only: true`, tmpfs `/tmp /var/run/apache2 /var/lock/apache2`, `cap_drop: [ALL]`, `cap_add: [SETUID, SETGID]`, `no-new-privileges:true` (compose.yaml:30-34). json-file logging, max-size 10m, max-file 3.
- frontend: built from `./frontend`. Image `${IMAGE_PREFIX:-flight-delay}/frontend:${APP_VERSION:-1.0.0}`. Port `${FRONTEND_PORT:-4200}:4200`. Env `API_BASE_URL: ${API_BASE_URL-http://localhost:5000}` (compose.yaml:51-52).
- frontend `depends_on: backend: condition: service_healthy` (compose.yaml:57-59). Healthcheck `wget -qO- http://127.0.0.1:4200/`, interval 10s, timeout 3s, retries 5, start_period 5s. `no-new-privileges` only; no `read_only` and no `cap_drop` on the frontend.
- Network: `flight-net` with `name: flight-delay-net`, `driver: bridge` (compose.yaml:75-77). Both services attach to it.
- Recorded local run (repo file, not re-measured): `docs/evidence/docker-compose-ps.txt` shows both containers `(healthy)` and `driver=bridge`, with both containers on the network.

### 1.2 Production stack (`deploy/ec2/compose.yaml`)
- Images `ghcr.io/${OWNER}/devopslab-221789-backend:${TAG:-latest}` and `...-frontend:${TAG:-latest}`. `OWNER` is required (`:?` guard).
- backend: `expose: ["5000"]` only, NO published host port. Healthcheck interval 15s, timeout 3s, retries 5, start_period 15s. Same hardening as local (read_only, cap_drop ALL + SETUID/SETGID, no-new-privileges).
- frontend: `ports: "80:4200"`. `API_BASE_URL: ""` (same origin, nginx proxies `/api/`). `depends_on: backend: condition: service_healthy`. Healthcheck interval 15s.
- Network `flight-net`, `driver: bridge` (no explicit name; compose derives it). Only the frontend publishes a host port.
- nginx `/api/` proxy to `http://backend:5000` with the Docker resolver 127.0.0.11 (frontend/nginx.conf:20-28).

### 1.3 `.env.example`
- Variable names only: `APP_VERSION`, `IMAGE_PREFIX`, `BACKEND_PORT`, `FRONTEND_PORT`, `CORS_ALLOWED_ORIGINS`, `API_BASE_URL` (.env.example).
- `.gitignore` ignores `.env` and `.env.*` but whitelists `!.env.example` (.gitignore:14-16; also present in `origin/main:.gitignore`, line 15-16). `git check-ignore -v .env.example` → ignored only by the `.env.*` rule overridden by the `!` rule; `git ls-files` shows `.env.example` is tracked and no other `.env*` file is tracked.
- Hard-coded secrets: none found. I grepped backend, frontend/src, e2e/tests, compose files, deploy/, .github and .env.example for password/secret/token/api key/private-key/`AKIA…`. The only hits were `secrets.GITHUB_TOKEN` (integration-e2e.yml:121), the comment "no SSH key or AWS secret" (integration-e2e.yml:178), and `HttpTokens=required` (deploy/ec2/README.md:56). Public identifiers that ARE committed (not secrets): Elastic IP `16.176.191.210`, instance id `i-04022f8a231cfac25`, SG id `sg-085ac3f11571b7843` (deploy/ec2/README.md:18-20).
- `.gitignore` also ignores `*.pem` and `ansible/inventory.ec2.ini`.

---

## 2. Dockerfiles, .dockerignore, image sizes

### 2.1 `backend/Dockerfile` (43 lines)
- Stages: `vendor` (`composer:2`, `composer install --no-dev --optimize-autoloader`, lines 6-9); `dataset` (`FROM scratch`, overridable by a named build context, lines 11-12); `runtime` (`php:8.3-apache`, line 15).
- Runtime hardening: `php.ini-production`, `a2dissite 000-default`, `a2dismod autoindex status`. Custom `vhost.conf` serves `/app/public` on port 5000 via a `FallbackResource`; `ServerTokens Prod`, `TraceEnable Off`.
- `EXPOSE 5000` (line 40). HEALTHCHECK interval 15s, timeout 3s, start-period 10s, retries 5 (lines 41-42).
- Non-root: there is NO `USER` directive. Line 43's comment says Apache's master process binds the port as root and serves requests as `www-data` (Apache default). Compose drops capabilities except SETUID/SETGID. So the container's PID 1 runs as root; the workers run as www-data. Do NOT claim "runs as non-root" without that qualifier.
- Labels: `org.opencontainers.image.title/description/version`.

### 2.2 `frontend/Dockerfile` (28 lines)
- Stages: `build` (`node:22-alpine`, `npm ci --no-audit --no-fund`, `npm run build:prod`, lines 5-10); `runtime` (`nginx:1.27-alpine`, line 13).
- `EXPOSE 4200` (line 26). HEALTHCHECK wget, interval 15s (lines 27-28). The runtime config script `docker/40-runtime-config.sh` writes `assets/config.json` from `API_BASE_URL` at container start and rejects quotes, backslashes, and spaces.
- Non-root: there is NO `USER` directive (nginx master runs as root, workers as `nginx`; this is the stock nginx image behaviour, not verified at runtime).

### 2.3 .dockerignore
- `backend/.dockerignore` exists (16 lines: vendor/, tests/, .phpunit.cache, phpunit.xml, coverage, .git, .env, *.md and others).
- `frontend/.dockerignore` exists (10 lines: node_modules, dist, .angular, .git, .env, *.md and others).

### 2.4 Image sizes
- Measured by me (2026-12-21, anonymous GHCR registry API, `latest` tag, linux/amd64 manifest; compressed layer + config bytes, which is the download size, NOT the unpacked size):
  - `ghcr.io/tauseef-221789/devopslab-221789-backend`: 26 layers, 185,902,576 B = 177.3 MiB (manifest `sha256:06c4db5f...`).
  - `ghcr.io/tauseef-221789/devopslab-221789-frontend`: 12 layers, 21,655,006 B = 20.7 MiB (manifest `sha256:74961c8e...`).
- Recorded in the repo, not measured by me: `docs/evidence/docker-compose-ps.txt` lists local `docker images` sizes `flight-delay/frontend:1.0.0 75.6MB`, `flight-delay/backend:1.0.0 747MB` (uncompressed, from a local build).
- GHCR tags present (registry tag list, measured): `latest, 1.0.0, 1.0, sha-d514f74, sha-d6e9bec, sha-e27f547, sha-1d0c41e, sha-05f282f, sha-7baa8b2, sha-a13ecbf, sha-3793c15` for both images. The images are anonymously pullable, so they are public.
- `gh api users/.../packages/.../versions` returned HTTP 403 (token lacks `read:packages`), so per-version sizes through the packages API are "not measured".

---

## 3. Workflows (3 files in `.github/workflows/`)

Common: all three set `permissions: contents: read` at the top. All three use `concurrency: group: <name>-${{ github.ref }}` with `cancel-in-progress: true`. All three have `workflow_dispatch`. None uses `tee`, so `set -o pipefail` is not needed. `grep -rn 'tee\|pipefail' .github/workflows` returned nothing. The only pipes are `curl | sed`/`curl | grep -q` in the deploy job, run under the GitHub default `bash -e` (without `pipefail`).

### 3.1 `backend-ci.yml` ("Backend CI (PHP)")
- Triggers: `push` on branches `main` and `feature/**`; `pull_request` on branches `main`; `workflow_dispatch`.
- `paths` on both push and pull_request: `backend/**`, `dataset/**`, `.github/workflows/backend-ci.yml` (lines 7-16).
- One job `phpunit`, matrix PHP 8.2 / 8.3 / 8.4 (`fail-fast: false`), `timeout-minutes: 10`, working dir `backend`.
- Steps in order: Checkout → setup-php (json, mbstring, no coverage, composer v2) → `composer validate --strict` → cache composer downloads → `composer install --no-interaction --no-progress --prefer-dist` → `composer lint` (`php -l` on every file in src, public, tests) → `vendor/bin/phpunit --colors=never --log-junit phpunit-junit.xml` → upload artifact `phpunit-report-php<ver>` (`if: always()`, path `backend/phpunit-junit.xml`).
- Last green run on main: Run 50268759771 (e27f547, 2026-12-18T09:42:27Z) https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759771. Jobs PHP 8.2/8.3/8.4 each ~14-15 s. Log line: `OK (21 tests, 673 assertions)`.
- ABSENT: PHPStan / Psalm / static analysis, code style (phpcs / php-cs-fixer), coverage report, Composer security audit.

### 3.2 `frontend-ci.yml` ("Frontend CI (Angular)")
- Triggers: same event/branch scheme. `paths`: `frontend/**`, `.github/workflows/frontend-ci.yml`. No dataset path.
- One job `lint-and-build`, matrix Node 20 / 22 (`fail-fast: false`), `timeout-minutes: 15`, working dir `frontend`.
- Steps in order: Checkout → setup-node (npm cache) → `npm ci` → `npm run lint` (`ng lint`, ESLint + angular-eslint) → `npm run build:prod` → verify `dist/flight-delay-benchmark/browser/index.html` exists and list the directory → upload artifact `frontend-dist` (only when `matrix.node == '22'`, retention 7 days).
- Last green run on main: Run 50268759544 (e27f547, 2026-12-18T09:42:27Z) https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759544. Node 22 81 s, Node 20 84 s.
- ABSENT: unit tests (there is no `test` script in `frontend/package.json`, no `*.spec.ts` file, and `tsconfig.spec.json` is unused); a separate type-check step (`tsc --noEmit` is not run, but `ng build` type-checks, and `tsconfig.json` has `strict: true` and `strictTemplates: true`); `npm audit`; coverage.

### 3.3 `integration-e2e.yml` ("Integration E2E and Deploy")
- Triggers: `push` on `main` and `feature/**` (NO `paths` filter, so it runs on any push, including docs-only); `pull_request` to `main` (no paths); `workflow_dispatch`.
- Env `EC2_URL: ${{ vars.EC2_URL || 'http://16.176.191.210' }}`.
- Job `e2e` ("Combined E2E (PHP API + Angular UI)", 25 min limit). Steps: checkout → `cp .env.example .env` → `docker compose up --build -d --wait --wait-timeout 420` → `docker compose ps` → setup-node 22 → `npm ci` + `npx playwright install --with-deps chromium` (in `e2e/`) → `npx playwright test` → `docker compose logs` (on failure) → upload artifact `e2e-report` (`if: always()`; paths e2e/playwright-report, e2e/screenshots, e2e/test-results) → job summary with `docker compose ps` → `docker compose down -v` (`if: always()`).
- Job `publish` ("Publish images (gated on E2E)"): `needs: e2e`; `if: github.event_name == 'push' && github.ref == 'refs/heads/main'`; `packages: write`. Steps: read `VERSION` (must match MAJOR.MINOR.PATCH) → buildx → GHCR login with `GITHUB_TOKEN` → docker/metadata-action tags `1.0.0`, `1.0`, `latest`, `sha-<short>` for backend, then frontend → build-push with GHA cache (`cache-from/to type=gha`). Build arg `APP_VERSION=<version>+<sha7>`.
- Job `deploy` ("Deploy to AWS EC2 (gated on publish)"): `needs: publish`, so the chain is e2e → publish → deploy. It has no `if:` of its own, but it can only run when `publish` ran, which means push to main only. It uses `environment: production` with url `EC2_URL`. Step 1 polls `$EC2_URL/api/health` every 15 s (up to 60 times = 15 min) until the `version` field equals the `<version>+<sha7>` just published. Step 2 smoke-tests: `/` contains `<app-root`, `/assets/config.json`, `/api/summary` contains `"experiment_count":36`, `/api/results?setting=pre_departure` contains `"count":18`, and `POST /api/predict/staged` with a bad body returns 400.
- Deploy mechanism: pull model. The EC2 host's systemd timer pulls `:latest` every 5 minutes (comment at integration-e2e.yml:177-178; deploy/ec2/user-data.sh:59-67). The workflow does not SSH and holds no AWS credentials.
- Last green run on main: Run 50272088839 (d514f74, 2026-12-18T10:03:03Z) https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50272088839.
- ABSENT: any Ansible step; deploy on pull_request (by design none); rollback; an explicit "register/login" flow (the app has no authentication; see section 10); a Trivy or other image scan; the GHCR image digest is not recorded in the run.
- Not exercised: `pull_request` triggers have never fired (the GitHub API reports 0 pull requests in the repo; branches were merged locally with `--no-ff`).

---

## 4. Test counts (measured)

- PHPUnit: 19 test methods (`grep -c 'function test'`: ApplicationTest.php 15, DatasetTest.php 4; `grep -c '#[Test]'` = 0, none use the attribute). One method (`testUnknownFiltersReturn404`, ApplicationTest.php:70-76) has a `#[DataProvider]` with 3 cases, so the runner executes 21 tests. CI log of Run 50268759771: `OK (21 tests, 673 assertions)`.
- Playwright: 14 `test(` calls (`e2e/tests/api.spec.ts` 9, `e2e/tests/ui.spec.ts` 5). One call (api.spec.ts:25-32) is inside a `for` loop over 2 settings, so 15 tests execute. CI log of Run 50272088839: `15 passed (5.2s)`. Config: 2 projects (`api`, `ui` on Desktop Chrome 1440x900), 1 worker, `retries: 1` in CI (e2e/playwright.config.ts).
- Frontend unit tests (`*.spec.ts`): 0 files.
- Total automated tests executing in CI: 21 PHPUnit + 15 Playwright = 36. (Coincidentally equal to the 36 experiments in the CSV; do not conflate them.)
- Also executed: 3 PHP versions x 21 tests and 2 Node versions x (lint + build).

---

## 5. Pipeline runs (measured with `gh`)

### 5.1 Latest green run of each workflow on `main`
| Workflow | Run | Commit | Created (UTC) | URL |
| --- | --- | --- | --- | --- |
| Backend CI (PHP) | 50268759771 | e27f547 | 2026-12-18T09:42:27Z | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759771 |
| Frontend CI (Angular) | 50268759544 | e27f547 | 2026-12-18T09:42:27Z | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759544 |
| Integration E2E and Deploy | 50272088839 | d514f74 | 2026-12-18T10:03:03Z | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50272088839 |

Backend CI has exactly 1 run in the repo's history, and Frontend CI has 2 (the other is Run 50267401301 on `feature/frontend-ci`, d98daf1). So the only backend-ci run is the one on main. `feature/php-backend` (fed66f9) shows no Backend CI run in the API. I do not know why (not verified); if a screenshot of a feature-branch backend run is needed, one does not exist in the run list.

### 5.2 Latest integration-e2e run on main (Run 50272088839): jobs
| Job | Conclusion | startedAt | completedAt | Duration |
| --- | --- | --- | --- | --- |
| Combined E2E (PHP API + Angular UI) | success | 2026-12-18T10:03:11Z | 2026-12-18T10:08:41Z (API value, unreliable) | 330 s as reported (unreliable; about 80 s derived) |
| Publish images (gated on E2E) | success | 2026-12-18T10:04:31Z | 2026-12-18T10:08:41Z (API value, unreliable) | 250 s as reported (unreliable; about 76 s derived) |
| Deploy to AWS EC2 (gated on publish) | success | 2026-12-18T10:05:47Z | 2026-12-18T10:08:41Z | 174 s |

Caveat (important): in this API output the `completedAt` of the e2e and publish jobs equals the run's end time (10:08:41Z), which is impossible for jobs that other jobs `need`. The Playwright log line `15 passed` is stamped 10:04:21Z and the publish job starts 10:04:31Z. So the 330 s and 250 s durations above are NOT real job durations; do not quote them. What can be derived from start times, which are reliable because each job starts when its `needs` finishes: e2e about 80 s (10:03:11Z to about 10:04:30Z), publish about 76 s (10:04:31Z to 10:05:47Z), deploy 174 s (10:05:47Z to 10:08:41Z; deploy is the last job, so its completion equals the run end). These derived values are approximate; they are start-to-next-start differences, not API-reported durations. Wall-clock of the whole run: 10:03:03Z to 10:08:41Z = 338 s.
- "Measured deploy time" = the deploy job duration: 174 s in Run 50272088839. The earlier run, Run 50270432727 (d6e9bec, 2026-12-18T09:52:49Z), shows deploy start 09:55:46Z and end 09:57:38Z = 112 s (same method: deploy is last). The deploy job includes the wait for the host's 5-minute timer plus the smoke test, so it is dominated by the polling interval.
- Artifacts of that run: `e2e-report` (1,860,748 B, not expired) plus two `.dockerbuild` build records.

### 5.3 Path-filter failure isolation (evidence by headSha)
- d98daf1 (branch `feature/frontend-ci`, push, 2026-12-18T09:34:01Z): only `Frontend CI (Angular)` ran (Run 50267401301). No Backend CI run exists for this sha. The commit touches only `frontend/**` and `frontend-ci.yml`.
- 4c5a70c on `feature/readme-links` and d514f74 on `main` (2026-12-18T10:03:03Z, files: README.md, docs/VIVA.md only): only `Integration E2E and Deploy` ran (Runs 50272089078 and 50272088839). Neither Backend CI nor Frontend CI ran, as the path filter specifies.
- e27f547 (merge to main touching everything): all three workflows ran (Runs 50268759771, 50268759544, 50268759535).
- Limit of this evidence: it shows the path filters selecting workflows, not a failure in one component leaving the other pipeline green. No failing run exists in the history (every run listed is `success`), so "a red backend does not block frontend" is shown by construction (separate workflow files, no `needs:` across them), not by a recorded red run.
- All 30 most recent main runs and the other branch runs were `success`. No failed run was found (`gh run list --limit 100`).

### 5.4 Earlier history (pre-restructure)
- Before the restructure, main ran `Docker Build and Tests`, `Deploy to GitHub Pages`, `Ansible - Configure and Verify Containers` and `Deploy to AWS EC2` (workflow_run). These workflows were removed at a4a6d80 / e27f547. Example run ids: Ansible run 50235021891 (1d0c41e, success), Deploy to AWS EC2 run 50235390116 (1d0c41e, success).

---

## 6. Live API (measured from this machine, not from AWS)

- Measured 2026-12-21, health 11:14:02Z-11:14:11Z, summary 11:14:11Z-11:14:20Z (UTC), 20 sequential requests each, `curl -s -o /dev/null -w '%{http_code} %{time_total}\n' --max-time 15`. Raw values in `/tmp/claude-1000/s/906726964815/scratchpad/health.txt` and `.../summary.txt`.
- `GET /api/health`: 20 x HTTP 200; median 399.0 ms, min 377.4 ms, max 429.4 ms.
- `GET /api/summary`: 20 x HTTP 200; median 409.5 ms, min 379.1 ms, max 590.5 ms.
- These are total request times from the audit host to Sydney (`ap-southeast-2`) with a new TCP connection per request, so they are dominated by network round-trip. They are not server processing time. Say so in the paper. The audit host's location is not recorded here.
- Health body (curl, 2026-12-21T11:14Z): `{"message":"PHP backend is healthy","status":"success","source":"CSV benchmark results","version":"1.0.0+d514f74","php":"8.3.38"}`. That means the live host is running the build of main HEAD (d514f74) on PHP 8.3.38, as of 2026-12-21.
- Summary body (first 600 chars): `experiment_count: 36, paper_style_count: 18, pre_departure_count: 18`, best paper-style row Random Forest + RandomOverSampler, test_accuracy 0.907.
- Repo-recorded health: `docs/evidence/live-api-health.json` shows version `1.0.0+e27f547` (an older build; the live site has since moved to d514f74).

---

## 7. AWS (taken from repository records; NOT observed in the AWS console)

Source: `deploy/ec2/README.md` and `deploy/ec2/user-data.sh`. I have no AWS access here and did not check any console. The live HTTP responses above confirm only that a host answers on that IP and runs the d514f74 build.
- Region `ap-southeast-2` (Sydney) (README:15, 48).
- Instance `i-04022f8a231cfac25`, Ubuntu 24.04 LTS, `t3.micro`, 12 GiB gp3, IMDSv2 required (`HttpTokens=required`) (README:18, 55-57).
- Elastic IP `16.176.191.210` (README:19).
- Security group `sg-085ac3f11571b7843` `flight-delay-web`: inbound 80/tcp from `0.0.0.0/0` only. No SSH (22) and no 5000. Outbound all (README:20-28).
- Access: "Systems Manager / EC2 Instance Connect if needed" (README:27); not verified that either is configured (an instance IAM role is not described anywhere in the repo).
- Deployment model: pull. EC2 user data installs Docker and the Compose plugin, adds 1 GiB swap, writes `/opt/flight-delay/.env` (`OWNER=tauseef-221789`, `TAG=latest`), and installs a systemd timer (`OnBootSec=30s`, `OnUnitActiveSec=5min`) that downloads `deploy/ec2/compose.yaml` from `raw.githubusercontent.com/.../main`, runs `docker compose pull -q` and `up -d --remove-orphans --wait --wait-timeout 300` (user-data.sh:35-70). No SSH key or cloud credentials in GitHub.
- Consequence: the deploy-time includes up to 5 minutes of timer latency. The GitHub Actions `deploy` job only observes the rollout; it does not perform it.
- `user-data.sh` comment says "Ubuntu 22.04/24.04 or Amazon Linux 2023". Only Ubuntu 24.04 is claimed as deployed.
- Evidence screenshot: `docs/evidence/live-aws-dashboard.png` (a browser capture of the live site, not an AWS console view). No console screenshot of the EC2 instance, security group, or Elastic IP exists in the repo.
- Cost note in README: t3.micro free-tier eligible; Elastic IP billed (README:76). Not verified.

---

## 8. Ansible, ML / model code

- Ansible at the HEAD of `origin/main`: ABSENT. `git ls-tree -r origin/main | grep ansible` returns nothing, and `ls-tree` on `origin/develop`, `feature/aws-deploy`, `feature/deployment-evidence`, `feature/readme-links` also returns 0 `ansible/` files.
- Ansible EXISTED in history and was deleted. It was added at 3793c15 (2026-12-18, "Harden Pages and Docker workflows, add GHCR publish and Ansible"). It was removed at a4a6d80 ("remove the Python-based Ansible playbooks and workflow (the PHP image has no Python)"), merged to main as e27f547. Files in the old tree (e.g. `git show 1d0c41e:ansible/deploy_ec2.yml`): `ansible.cfg`, `deploy_ec2.yml` (SSH deploy to EC2: bootstrap Docker, copy compose, GHCR login, pull, `up --wait`, uri health checks), `install_monitoring.yml` (apt/apk monitoring packages in containers, idempotent), `inventory.ini`, `inventory.ec2.example.ini`, `requirements.yml`, and `.github/workflows/ansible.yml` (syntax-check, ansible-lint, run twice, second run must change nothing).
- Remote branches that still contain the 6 Ansible files (stale, older snapshots): `feature/repo-structure` (b9978e5), `feature/php-backend` (fed66f9), `feature/frontend-ci` (d98daf1), `feature/integration-e2e` (e653957), `feature/docker-compose` (477053f). Those are unmerged feature-branch tips that were branched before the removal. They are NOT on main. The playbooks there target the old Python/Flask stack and have not been verified against the PHP image.
- Ansible run history (when it was in the repo): `Ansible - Configure and Verify Containers` ran 5 times on main, all `success` (e.g. Run 50235021891, 50232304094, 50223736514, 50223204132, 50222341241). Logs of whether the second-run `changed=0` check passed: not verified (not read).
- ML / model service: ABSENT from the repository. No training code, no notebooks (`find -name '*.ipynb'` returned nothing), no model artifacts. The API reports `GET /api/model-status` "which trained artifacts exist (none do)" and `POST /api/predict/staged` returns 503 "unavailable" for a valid flight (backend/README.md; README.md:162). On main's history, `backend/app.py` and `backend/test_app.py` (Flask) were removed at b9978e5. The 36-row CSV (the benchmark results table) is the only data artifact; the raw flight records and the training scripts are not in the repo.
- Local-only, NOT in the repository (untracked/ignored in the audit working tree): `research/prepare_data.py`, `scripts/download_bts.sh`, `data/raw/*.zip`. Do not cite them as repo content.

---

## 9. README checks (`README.md`, 163 lines)

### 9.1 Required elements
| Element | Status | Proof |
| --- | --- | --- |
| Quick-links table | PRESENT | README:16-97, many tables (live app, GitHub, code, GHCR images, evidence) |
| Research contribution and dataset | PARTLY | Dataset link rows at README:51-52 and a layout row at :103; the opening paragraph (:3-5) describes the dashboard. There is no research-contribution paragraph and no dataset description in the README body (the data dictionary is in `dataset/README.md`) |
| Architecture | PRESENT | ASCII diagram README:10-14 plus the layout table :99-111 |
| Local and compose guide | PRESENT | "Run it locally" README:113-124 |
| CI/CD evidence | PRESENT | Modules 1-3 README:126-148; `docs/evidence/ci-runs.md` (points at e27f547 runs, not the newest d514f74 run) |
| AWS and Ansible proof | PARTLY | AWS: PRESENT (README:150-153, deploy/ec2/README.md). Ansible: ABSENT |
| Paper link and target journal | PARTLY | Paper PDF link PRESENT (README:75). Target journal: ABSENT (grep for "journal" in README.md and docs/VIVA.md finds nothing) |

### 9.2 Stale or contradictory lines
- README:126 and `deploy/ec2/README.md:1` frame the work as "The four modules"; the assignment has five (module 5 Ansible + paper is not represented).
- `dataset/README.md:10` lists models "Random Forest, Gradient Boosting, SVC, Logistic Regression, Naive Bayes, KNN". The CSV has 6 rows each of Random Forest, SVC, Logistic Regression, Naive Bayes, KNN and Decision Tree, and no Gradient Boosting row (`cut -d, -f2 | sort | uniq -c`). The frontend (`paper-viewer.component.ts:40`, `quick-metrics.component.ts:21`) and the paper say Decision Tree. The dataset README is wrong.
- `paper/research-paper.html` (and presumably `paper/research-paper.pdf`) describe a Flask 3 API, pytest, "six tests", and a GitHub Pages deployment (lines 50, 56, 76, 135, 152, 163-164, 169). The code is PHP with PHPUnit (21 tests) and an EC2 deployment. The committed paper is stale and contradicts the repo. `paper/paper-page-preview.png` is likely stale too (not opened).
- `submission-evidence/TEST_RESULTS.md` and the screenshots in `submission-evidence/` describe the earlier Flask lab (6 and 9 Flask tests, "Flask backend is healthy", workflows `Docker Build and Tests`/`Deploy to GitHub Pages`). They contradict the current stack. Also `frontend/src/assets/paper.pdf` and `newreq.pdf` are in the tree (assignment/paper binaries; contents not read).
- README:131 says "PHPUnit (21 tests)": matches the executed count (21), though the code has 19 test methods (3-case data provider). README:145 says "15 Playwright tests": matches the executed count (15), though the code has 14 `test(` calls. Both are correct as executed counts; say "executed" in the paper.
- README:25-26 lists `/api/health` twice (as "Backend (PHP API) home" and "Health + PHP version + build"). The PHP API home is actually `/` (backend/README.md routes table).
- README:56 links a "Release tag `v1.0.0`" page: the tag `v1.0.0` exists, but `gh api releases` returns no GitHub Release object.
- README:138 says local images are tagged `flight-delay/backend:1.0.0`; matches compose. README:139 "explicit bridge network": correct (flight-delay-net).
- `docs/evidence/ci-runs.md:1` is headed "all green on main, commit e27f547"; newer green runs exist (d514f74).
- README mentions "Flask" nowhere (grep clean), so there is no Flask-vs-PHP contradiction inside README.md itself; the contradictions are in `paper/`, `submission-evidence/` and the old git history.
- The README's "Limits" section is accurate: no trained model is deployed.

---

## 10. Requirement table: 5 assignment modules

The assignment brief (`newreq.pdf`) was not read by me. The wording below uses the five module names in the task brief; I judge each against what the repo contains.

| # | Module | Status | Proof |
| --- | --- | --- | --- |
| 1 | Git + dataset + separate CI | MET (small gaps) | Feature branches (`feature/repo-structure, php-backend, frontend-ci, docker-compose, integration-e2e, aws-deploy, deployment-evidence, readme-links`, plus `develop`) merged `--no-ff` into main (`git log`); dataset in `dataset/` with README; two separate path-filtered CI workflows with their own runs (50268759771, 50268759544). Gaps: no PHPStan, no frontend unit tests, no real pull requests (0 in GitHub), `dataset/README.md` has a wrong model name, only 1 backend CI run exists |
| 2 | Docker + Compose | MET | Two Dockerfiles (multi-stage) + two `.dockerignore`; `compose.yaml` with healthchecks, `depends_on: service_healthy`, bridge network `flight-delay-net`, `.env.example`; semver tags `1.0.0`, `1.0`, `latest`, `sha-*` in GHCR (anonymous pull works). Gaps: no `USER` directive (root master process in both images); frontend not read-only |
| 3 | Integration + combined E2E gate | MET | `integration-e2e.yml`: compose up `--wait`, 15 Playwright tests (API + CORS + UI research and user flows) passed (log of Run 50272088839); `publish needs e2e`, `deploy needs publish`; artifact `e2e-report`. Gap: the "user flow" is a flight-validation form, not register/login (the app has no auth); no frontend unit tests |
| 4 | AWS EC2 | MET (evidence is indirect) | Live site answers (health 200 x20, section 6); build `1.0.0+d514f74` is live; deploy job smoke-tests; documented instance, EIP, SG (only 80) in `deploy/ec2/README.md`. Gaps: no AWS console screenshots in the repo; the SG/instance details are from the README only; HTTP only, no TLS; pull model, not SSH |
| 5a | Ansible | MISSING | `ansible/` absent on main and all current branches except 5 stale feature branches (section 8). Removed deliberately at a4a6d80. The old workflow `ansible.yml` ran successfully before removal |
| 5b | Journal paper | PARTLY | A paper exists (`paper/research-paper.pdf` + `.html`) but it describes the Flask/GitHub-Pages era and contradicts the current code. No target journal named anywhere in the repo. (A new paper draft is in the untracked `docs/paper/`, not audited.) |

---

## Owner gaps (each with exact fix steps)

1. Ansible is missing (module 5). Steps: create `ansible/` on a feature branch (`git switch -c feature/ansible main`); write `ansible/inventory.ini` with the EC2 host (Elastic IP `16.176.191.210`, user `ubuntu`) and `ansible/deploy_ec2.yml` that (a) installs Docker (reuse `deploy/ec2/bootstrap.sh`), (b) copies `deploy/ec2/compose.yaml` to `/opt/flight-delay`, (c) `docker compose pull && up -d --wait`, (d) uri-checks `http://127.0.0.1/api/health`. The old files are recoverable with `git show 1d0c41e:ansible/deploy_ec2.yml`. The old playbooks used Python modules inside the containers, so keep Ansible on the host only. This needs SSH or SSM access, but the security group has no port 22: either add 22/tcp from your own IP, or use `community.aws.aws_ssm` connection. Add a fourth workflow `ansible.yml` (syntax-check + `ansible-lint` + second run `changed=0`) restricted by `paths: ansible/**`. Capture the first-run and second-run output (`changed=0`) as evidence in `docs/evidence/ansible-*.txt`. Only the owner can open the SG port or provide credentials.
2. Paper is stale (module 5b). Steps: replace `paper/research-paper.html`/`.pdf` with the new draft; remove every Flask/pytest/GitHub-Pages sentence (list in section 9.2); name the target journal in `README.md` and the paper header; keep the test counts as 21 PHPUnit + 15 Playwright (executed).
3. README lacks a research-contribution paragraph, a target-journal line, and an Ansible section. Steps: add a "Research contribution and dataset" section (what the 36 experiments are, link to `dataset/README.md`); add "Paper and target journal"; change "four modules" to five; add an "AWS and Ansible proof" section with the Ansible evidence from item 1.
4. `dataset/README.md:10` wrongly lists Gradient Boosting. Fix: replace with "Decision Tree" (the CSV has Random Forest, Decision Tree, SVC, Logistic Regression, Naive Bayes, KNN).
5. Stale evidence files: `submission-evidence/` (Flask lab) and `docs/evidence/ci-runs.md` (e27f547). Steps: delete or move `submission-evidence/` into an `archive/` folder labelled "previous lab"; update `ci-runs.md` to the latest green runs in section 5.1.
6. No PHPStan, no frontend unit tests, no type-check step. Steps: `composer require --dev phpstan/phpstan`, add a `phpstan.neon` (level 5+) and a `composer analyse` script, then add a "Static analysis" step after `composer lint` in `backend-ci.yml`. For the frontend, add Karma/Jasmine specs (`ng test --watch=false --browsers=ChromeHeadless`; `tsconfig.spec.json` already exists), a `test` script and a CI step; add `npx tsc --noEmit -p tsconfig.app.json` as a type-check step. Only needed if the assignment checklist requires these; the current pipelines pass without them.
7. No real pull requests (0 in GitHub). The `pull_request` trigger has never run. Fix: for the next change, push a feature branch and open a PR to `main`; record the PR run URL as evidence of the gating on PRs.
8. Isolation evidence has no red run. Optional proof: on a throwaway branch, push a deliberate PHPUnit failure touching only `backend/`; show Backend CI red and Frontend CI not triggered/green; then delete the branch. (Do not do this on main.)
9. AWS evidence is indirect. Steps: take console screenshots of the EC2 instance (state, type, AZ, EIP), the security group inbound rules (80 only), and the Elastic IP association, and save them to `docs/evidence/aws-*.png`; they are the only way to prove section 7 beyond the README text. Also confirm the GHCR packages are public (anonymous pull already succeeded in this audit).
10. Containers run the main process as root (no `USER`). Optional hardening: document the limitation in the paper (Apache/nginx master binds port as root, drops to www-data/nginx), or switch to unprivileged images (`nginxinc/nginx-unprivileged`, Apache on port >1024 with a non-root user).
11. Image size reporting: GHCR package-version API needs a `read:packages` token. The values in section 2.4 are compressed registry sizes measured anonymously; if the paper needs local uncompressed sizes, run `docker images` after a local build (not done here: no `docker compose up` while the machine is busy).
12. Optional: create a GitHub Release for the existing tag `v1.0.0`, since README:56 links the release page (`gh release create v1.0.0`).
13. Measured latency (section 6) comes from one client host, so state the client location in the paper, or re-measure from a machine in or near `ap-southeast-2`.

### Not verified (and why)
- AWS resource state: no console or CLI access in this audit.
- Exact e2e and publish job durations: the API's `completedAt` for those jobs equals the run end, so only derived approximations are given; step-level `completedAt` was not returned. Deploy duration (174 s) is valid but includes the 5-minute timer wait.
- Whether the Ansible workflow's idempotency check passed in the past: logs not read.
- Whether feature-branch Backend CI runs ever existed: none appear in `gh run list` (runs may have been pruned or never triggered).
- Contents of `newreq.pdf` (assignment brief), `paper/research-paper.pdf` and the PNG screenshots: not opened.
- Runtime user inside the nginx container: not run (stock image behaviour assumed).
