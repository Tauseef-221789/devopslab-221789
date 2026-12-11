# Verification Results

Date: 2026-12-11

## Flask backend tests

Command: `docker compose -f compose.yaml exec backend pytest -q`

Result:

```text
...                                                                      [100%]
3 passed in 0.09s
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
