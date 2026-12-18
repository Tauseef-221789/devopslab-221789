# Viva guide

## 5-minute demo script
1. **Repo** (Module 1): show `dataset/`, `backend/`, `frontend/`, the **Branches** page and the **Actions** tab. Open `backend-ci.yml` and `frontend-ci.yml`: separate files, separate triggers, green runs.
2. **Docker** (Module 2): show the two Dockerfiles and `.dockerignore`s, then `compose.yaml` (bridge network, `.env`, healthchecks) and `docs/evidence/docker-compose-ps.txt`. Image tags are semantic (`1.0.0`, `1.0`, `latest`, `sha-…`).
3. **Integration** (Module 3): open the live dashboard, switch the setting, submit the flight form. Then open `integration-e2e.yml`: **e2e → publish → deploy**, each `needs` the previous one.
4. **AWS** (Module 4): open the live URL and `/api/health` (shows the running build), then the security group: only port 80.

## Likely questions
| Question | Answer |
| --- | --- |
| Why two separate CI pipelines? | Backend and frontend change independently. Path filters mean a PHP change never runs Node and vice versa, and a broken frontend cannot block the backend. |
| What does the third pipeline add? | It tests the *integration*: the real containers started with `docker compose`, a real browser, real CORS. It also gates publishing and deployment. |
| How is deployment gated? | `publish` has `needs: e2e` and `deploy` has `needs: publish`. If E2E fails, no image is pushed and nothing reaches AWS. |
| What is CORS and where is it handled? | Browsers block a page on one origin from reading responses from another unless the server sends `Access-Control-Allow-Origin`. `Cors.php` allows the origins in `CORS_ALLOWED_ORIGINS`, answers preflight `OPTIONS` with 204 and sets `Vary: Origin`. Locally the UI (port 4200) calls the API (port 5000) cross-origin. |
| Why is port 5000 closed on AWS? | Least privilege. On the server the browser calls `/api/...` on port 80 and nginx forwards it to the PHP container over the private bridge network, so only port 80 is open. No SSH is open either. |
| Why is there no SSH deploy? | The instance *pulls* new images every 5 minutes (systemd timer), so no key or cloud credential is stored in GitHub. The deploy job waits until `/api/health` reports the new build. |
| How are image tags chosen? | `VERSION` holds `MAJOR.MINOR.PATCH`; CI publishes `1.0.0`, `1.0`, `latest` and `sha-<commit>`. The running build is visible in `/api/health` as `1.0.0+<commit>`. |
| What is the bridge network for? | Containers on `flight-delay-net` reach each other by service name (`backend:5000`) while staying isolated from other networks. |
| Why does prediction return 503? | The project has no raw flight data or trained model. The API validates the input and says "unavailable" instead of inventing a number. |
| What does a green pipeline prove? | The code builds, the tests pass and the stack works end to end. It does not prove model accuracy or production readiness. |
| What would you improve? | HTTPS with a domain (CloudFront or a load balancer), a trained model artifact, auto-scaling and monitoring. |

## If something goes wrong during the viva
* Live site not loading: it is plain HTTP, so type `http://16.176.191.210/`. If the instance was stopped, start it in EC2 (the Elastic IP stays the same).
* The EC2 instance needs up to 5 minutes after a new push to show the new build.
* Fallback demo: `docker compose up --build -d`, then http://localhost:4200.
