# Ansible module: monitoring tool in every container (Module 5)

`install_monitoring.yml` installs and verifies **htop** in all running containers of the stack in one run.

| File | Purpose |
| --- | --- |
| `inventory.ini` | Group `app_containers` = `flight-delay-backend` + `flight-delay-frontend`, reached with `community.docker.docker` (`docker exec`, no SSH) |
| `install_monitoring.yml` | Idempotent playbook: install (if missing) then verify `htop --version` |
| `compose.ci-monitoring.yaml` | CI-only override that lifts the backend hardening (read-only filesystem, dropped capabilities) so packages can be installed |

## Design

- The containers have **no Python**, so the playbook uses `gather_facts: false` and only the `raw` module.
- The package manager is chosen in shell: `apk` (frontend, `nginx:1.27-alpine`) or `apt-get` (backend, `php:8.3-apache`, Debian).
- Idempotency: the install task first checks `command -v htop`. It prints `ALREADY_INSTALLED` (reported as `ok`) or
  `INSTALLED` (reported as `changed`). The verify task and the version `debug` never report a change.
  Run 1 therefore shows `changed=1` per container and run 2 shows `changed=0`.

## Run it

```bash
python3 -m pip install ansible-core        # or: pipx install ansible-core
ansible-galaxy collection install community.docker
docker compose up --build -d --wait         # containers must be running (docker CLI on the same host)
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml   # run 1: changed=1 per host
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml   # run 2: changed=0
```

The production backend container is hardened (read-only root filesystem, `cap_drop: ALL`), which rightly blocks
`apt-get install`. For a run that installs into the backend, start the stack with the override:

```bash
docker compose -f compose.yaml -f ansible/compose.ci-monitoring.yaml up -d --wait
```

## In the pipeline

`.github/workflows/integration-e2e.yml` (job `e2e`), after the Playwright tests: it recreates the containers with the
override, installs `ansible-core` and `community.docker`, runs the playbook twice (`ansible-run1.log`, `ansible-run2.log`),
and **fails unless** both recaps list both containers with `unreachable=0 failed=0` and the second run has no
`changed=` above 0. Both logs are uploaded as the `ansible-logs` artifact (`if: always()`).

## On the EC2 host

The EC2 deployment is pull-based (systemd timer), and GitHub never connects to it, so the pipeline does not run
Ansible against EC2. The playbook runs against the CI containers. The owner can run it on the EC2 host, where the
containers have the same names, with the same inventory:

```bash
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml
```

(on the host where the containers run; the hardened backend there needs the override above to accept the install).
