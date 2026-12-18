# CI evidence (all green on `main`, commit `e27f547`)

| Pipeline | Result | Run |
| --- | --- | --- |
| Frontend CI (Angular) | success | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759544 |
| Backend CI (PHP) | success | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759771 |
| Integration E2E and Deploy | success | https://github.com/Tauseef-221789/devopslab-221789/actions/runs/50268759535 |

The `Integration E2E and Deploy` run contains three jobs: **Combined E2E**, **Publish images (gated on E2E)** and **Deploy to AWS EC2 (gated on publish)**. Its `e2e-report` artifact holds the Playwright report and screenshots.

