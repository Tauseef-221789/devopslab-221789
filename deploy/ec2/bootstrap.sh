#!/usr/bin/env bash
# Installs Docker Engine and the Compose plugin on a fresh EC2 instance.
# Works on Ubuntu 22.04/24.04 and Amazon Linux 2023. Safe to run more than once.
# Use it as EC2 "User data" at launch, or run it over SSH:  sudo bash bootstrap.sh
set -euo pipefail

if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  echo "Docker and Compose already installed"; exit 0
fi

. /etc/os-release
case "$ID" in
  ubuntu|debian)
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y
    apt-get install -y ca-certificates curl
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
    chmod a+r /etc/apt/keyrings/docker.asc
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$ID ${VERSION_CODENAME} stable" \
      > /etc/apt/sources.list.d/docker.list
    apt-get update -y
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    DEFAULT_USER=ubuntu
    ;;
  amzn)
    dnf install -y docker
    mkdir -p /usr/local/lib/docker/cli-plugins
    curl -fsSL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
      -o /usr/local/lib/docker/cli-plugins/docker-compose
    chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
    DEFAULT_USER=ec2-user
    ;;
  *) echo "Unsupported OS: $ID" >&2; exit 1 ;;
esac

systemctl enable --now docker
id "$DEFAULT_USER" >/dev/null 2>&1 && usermod -aG docker "$DEFAULT_USER"
mkdir -p /opt/flight-delay && chown "$DEFAULT_USER" /opt/flight-delay 2>/dev/null || true
docker --version && docker compose version
