# Deploying to AWS EC2

The stack runs on one EC2 instance with Docker Compose. CI builds and tests the images, publishes them to GitHub Container Registry (GHCR), and the **Deploy to AWS EC2** workflow pulls those exact images onto the instance and smoke-tests them from the internet.

```
push to main ─► Docker Build and Tests ─► GHCR images (latest + sha-xxxxxxx)
                                   └─► Deploy to AWS EC2 ─► SSH ─► docker compose pull / up ─► smoke test
```

| URL | What |
| --- | --- |
| `http://<EC2_PUBLIC_IP>/` | Angular dashboard (nginx, port 80 → container 4200) |
| `http://<EC2_PUBLIC_IP>:5000/api/health` | Flask API (gunicorn) |

## 1. Launch the instance (once)

In the AWS console, **EC2 → Launch instance**:

- **AMI:** Ubuntu Server 24.04 LTS (Amazon Linux 2023 also works; then the SSH user is `ec2-user`).
- **Instance type:** `t2.micro` or `t3.micro` (free-tier eligible). The images are prebuilt, so nothing is compiled on the instance.
- **Key pair:** create one, e.g. `flight-delay`, and download the `.pem` file.
- **Security group, inbound rules:**
  - SSH 22 from **My IP**. GitHub-hosted runners use changing addresses, so for CI deploys either allow 22 from `0.0.0.0/0` with key-only login (the Ubuntu default) or use a self-hosted runner.
  - HTTP 80 from `0.0.0.0/0`.
  - Custom TCP 5000 from `0.0.0.0/0` (only if the API should be public).
- **User data (optional):** paste the contents of `bootstrap.sh` so Docker is installed at first boot. The workflow also installs it if missing.
- Optional: allocate an **Elastic IP** and associate it, so the address survives a stop/start.

## 2. Add the repository secrets (once)

**Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Value |
| --- | --- |
| `EC2_HOST` | Public IP or DNS name of the instance |
| `EC2_SSH_KEY` | Full contents of the `.pem` file, including the `BEGIN`/`END` lines |
| `EC2_KNOWN_HOSTS` | The instance's SSH host key, from your own computer: `ssh-keyscan -H <EC2_HOST>` (check the fingerprint against **EC2 → Actions → Monitor → Get system log**) |
| `EC2_USER` | Optional. `ubuntu` (default) or `ec2-user` on Amazon Linux |

Until `EC2_HOST`, `EC2_SSH_KEY` and `EC2_KNOWN_HOSTS` exist, the deploy workflow skips with a notice and stays green.

## 3. Deploy

- Automatically: every push to `main` that passes **Docker Build and Tests** is deployed with its `sha-xxxxxxx` image tag.
- Manually: **Actions → Deploy to AWS EC2 → Run workflow** (deploys `latest`).

The job summary shows the live URLs.

## Alternative: pull-based updates, no SSH secrets

Paste `user-data.sh` into **Advanced details → User data** when launching the instance. Only port 80 needs to be open. At first boot it installs Docker. It also installs a systemd timer that downloads `deploy/ec2/compose.yaml` from `main` every 5 minutes and runs `docker compose pull && up -d`. New images reach the instance without any GitHub secrets. This requires the two GHCR packages (`devopslab-221789-backend`, `devopslab-221789-frontend`) to be **public** (Package settings → Change visibility).

## Alternative: deploy with Ansible from your computer

```bash
cd ansible
cp inventory.ec2.example.ini inventory.ec2.ini   # set ansible_host and the .pem path
export OWNER=tauseef-221789
export GHCR_TOKEN=<token with read:packages>     # only if the GHCR packages are private
ansible-playbook -i inventory.ec2.ini deploy_ec2.yml
ansible-playbook -i inventory.ec2.ini deploy_ec2.yml   # second run: changed=0
```

`inventory.ec2.ini` and `*.pem` are git-ignored.

## Manual deploy over SSH

```bash
scp -i flight-delay.pem deploy/ec2/bootstrap.sh deploy/ec2/compose.yaml ubuntu@<EC2_HOST>:~
ssh -i flight-delay.pem ubuntu@<EC2_HOST>
sudo bash bootstrap.sh
sudo OWNER=tauseef-221789 docker compose -f compose.yaml up -d --wait
```

## Costs and clean-up

A micro instance is free-tier eligible for new accounts, but storage, public IPv4 addresses and usage beyond the free tier are billed. Stop or terminate the instance and release any Elastic IP when it is no longer needed.
