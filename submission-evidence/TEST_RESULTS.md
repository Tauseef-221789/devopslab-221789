# Verification Results

Date: 2026-12-11

## Flask backend tests

Command: `docker compose -f compose.yaml exec backend pytest -q`

Result:

```text
...                                                                      [100%]
6 passed in 0.06s
```

## Full-stack runtime

- Frontend container: `http://localhost:4200`
- Backend container: `http://localhost:5000`
- Verified backend endpoint: `http://localhost:5000/api/health`
- Verified response: `Flask backend is healthy`

## GitHub Actions

- Commit: `9ade4de`
- Workflow: `Docker Build and Tests`
- Result: completed successfully
- Duration: 1m 36s
- Workflow: `Deploy to GitHub Pages`
- Result: completed successfully
- Duration: 50s

## GitHub Pages

- URL: https://tauseef-221789.github.io/devopslab-221789/
- Result: live page loaded with title `Flight Delay Prediction Benchmark`

## Saved screenshots

- `desktop-app.png`
- `mobile-app.png`
- `github-actions.png`
- `github-pages.png`

## Backend-driven redesign verification

- Angular production build: passed
- Flask API tests: `6 passed in 0.06s`
- Live summary endpoint: 36 experiments
- Live paper-style result count: 18
- Live best paper-style test accuracy: 0.907 by Random Forest with RandomOverSampler
- Desktop, pre-departure, and mobile screenshots captured.

## Two-stage prediction verification

- Flask staged-prediction tests: `9 passed in 0.06s`
- Missing trained artifacts are reported through HTTP 503.
- Missing input fields are reported through HTTP 400.
- The UI contains no synthetic prediction, duration, or explanation output.
- Desktop screenshot: `two-stage-desktop.png`
- Mobile screenshot: `two-stage-mobile.png`

## Latest GitHub verification

- Commit: `ee40182`
- Docker Build and Tests: completed successfully
- Deploy to GitHub Pages: completed successfully
- Latest Actions screenshot: `latest-github-actions.png`
- Latest Pages screenshot: `latest-github-pages.png`
- Pages correctly disclosed that the Flask API is unavailable outside the local Docker stack.
