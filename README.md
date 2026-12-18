# Flight Delay Prediction Benchmark Website

This is an Angular (v17+) web application that reproduces and presents the methodology and results of the research paper:
> **Flight delay prediction: Evaluating machine learning algorithms for enhanced accuracy** (AlBassam & AlShahrani, 2025, PLOS ONE)

## Live site
[Open the Flight Delay Prediction Benchmark Website](https://tauseef-221789.github.io/devopslab-221789/)

## Deployment to AWS EC2
The full stack (dashboard on port 80, Flask API on port 5000) can be deployed to an EC2 instance by the **Deploy to AWS EC2** workflow, which runs after the Docker images are published to GHCR. Setup steps, required secrets and an Ansible alternative are in [deploy/ec2/README.md](deploy/ec2/README.md).

## Deployment to GitHub Pages
1. In **Settings > Pages**, set the build and deployment source to **GitHub Actions**.
2. Push to the `main` branch or run **Deploy to GitHub Pages** from the **Actions** tab.

The workflow builds the Angular app with the repository path as its base URL and deploys it to GitHub Pages. The published site URL appears in the deployment job summary.

## Lab 13 — Angular + Flask with Docker and GitHub Actions

This repository keeps the existing flight-delay benchmark and adds a REST API and container setup.

### Run locally without Docker

```powershell
cd backend
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

In a second terminal:

```powershell
npm start
```

Open `http://localhost:4200` for the dashboard. It is fully static and does not call the backend. The Flask API runs separately and its health endpoint is `http://localhost:5000/api/health`.

### Run the complete stack with Docker Compose

```powershell
docker compose up --build
```

Open `http://localhost:4200`. Stop and remove the services with:

```powershell
docker compose down
```

### API endpoints

- `GET /` — backend welcome response
- `GET /api/hello` — integration response used by the Angular button
- `GET /api/health` — container health response

### Automated verification

The backend tests run with `pytest` from `backend/`. `.github/workflows/docker-ci.yml` checks out the repository, tests Flask, builds Angular, builds both Docker images, starts Compose, and requests `/api/health` on every push and pull request.

The existing `.github/workflows/deploy.yml` separately publishes the static Angular app to GitHub Pages. A successful Docker build proves that the configured containers build; it does not prove model accuracy or public deployment.

## Redesigned research dashboard

The Angular frontend is a backend-driven research dashboard. It no longer reads the benchmark table directly from a static frontend CSV.

- `GET /api/summary` returns the experiment count and strongest paper/pre-departure configurations.
- `GET /api/results?setting=paper_style` returns the 18 published-style benchmark rows.
- `GET /api/results?setting=pre_departure` returns the 18 stricter pre-departure benchmark rows.
- The Flask backend reads `backend/flight_delay_results.csv` and includes it in the Docker image.

The dashboard has desktop and mobile layouts, model ranking bars, detailed metrics, published-paper comparisons, setting tabs, loading feedback, and API error feedback.

## Two-stage flight prediction interface

The dashboard includes a staged prediction form for delay classification, conditional duration estimation, and Explainable AI factors.

- `GET /api/model-status` reports whether trained stage artifacts are available.
- `POST /api/predict/staged` validates carrier, airports, scheduled hour, and distance.
- The API returns HTTP 503 until real stage-one and stage-two model artifacts are installed.
- It does not generate synthetic probabilities, duration estimates, or explanations.

Required future artifacts:

- `stage1_delay_classifier.joblib`
- `stage2_duration_regressor.joblib`
- `stage2_feature_metadata.json`

## DevOps automation

| Part | File | What it does |
| --- | --- | --- |
| GitHub Pages | `.github/workflows/deploy.yml` | Builds Angular with the repo base-href, adds a `404.html` SPA fallback, checks the benchmark CSV is in the build, deploys on push to `main` (pull requests only build). |
| Docker CI | `.github/workflows/docker-ci.yml` | Angular build, backend pytest, `docker compose up --wait`, API + proxy checks, then publishes images to GHCR on `main`. |
| Images | `ghcr.io/<owner>/devopslab-221789-backend` and `-frontend` | Tags `latest` and the short commit SHA. Run them with `OWNER=<owner> docker compose -f compose.registry.yaml up -d`. |
| Ansible | `ansible/` + `.github/workflows/ansible.yml` | Configures the running containers over the Docker connection (no SSH) and checks health. A second run must report `changed=0`. |

Backend container: gunicorn, non-root user, Docker healthcheck. The frontend container is independent of it: the Angular app reads the bundled CSV and nginx has no `/api` proxy.

Run Ansible locally:

```bash
pip install ansible-core
ansible-galaxy collection install -r ansible/requirements.yml
docker compose up -d --build --wait
cd ansible && ansible-playbook install_monitoring.yml
```

Model training: the staged prediction models need the raw flight dataset, which is not stored in this repo. Until the model artifacts exist, `/api/predict/staged` honestly returns 503 and `/api/model-status` reports `not_available`.
