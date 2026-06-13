#!/usr/bin/env bash
# One-command production deploy for tennis-predictor-fastapi.
# Run on a fresh Ubuntu/Debian server as root:
#
#   curl -fsSL https://raw.githubusercontent.com/toj1ro/tennis-predictor-fastapi/main/deploy.sh | bash
#
# Idempotent: safe to re-run (pulls latest, keeps existing .env.prod).
set -euo pipefail

REPO="https://github.com/toj1ro/tennis-predictor-fastapi.git"
DIR="/opt/tennis-predictor-fastapi"

echo "==> Installing base packages (git, curl, openssl) ..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq git curl openssl ufw >/dev/null

echo "==> Installing Docker (+ compose plugin) ..."
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh >/dev/null
fi
systemctl enable --now docker >/dev/null 2>&1 || true

echo "==> Configuring registry mirror (avoid Docker Hub anon pull rate limit) ..."
mkdir -p /etc/docker
if ! grep -qs registry-mirrors /etc/docker/daemon.json 2>/dev/null; then
  cat > /etc/docker/daemon.json <<'JSON'
{ "registry-mirrors": ["https://mirror.gcr.io"] }
JSON
  systemctl restart docker
  sleep 2
fi

echo "==> Ensuring swap (frontend build needs memory) ..."
if [ "$(free -m | awk '/^Swap:/{print $2}')" = "0" ]; then
  fallocate -l 2G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=2048
  chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "==> Opening firewall ports 80/443 ..."
if command -v ufw >/dev/null 2>&1; then
  ufw allow OpenSSH >/dev/null 2>&1 || true
  ufw allow 80/tcp  >/dev/null 2>&1 || true
  ufw allow 443/tcp >/dev/null 2>&1 || true
  yes | ufw enable  >/dev/null 2>&1 || true
fi

echo "==> Fetching project into $DIR ..."
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" pull --ff-only
else
  git clone --depth 1 "$REPO" "$DIR"
fi
cd "$DIR"

echo "==> Detecting public IP ..."
IP="$(curl -fsS4 ifconfig.me || curl -fsS4 https://api.ipify.org)"
DOMAIN="${IP}.nip.io"
echo "    domain: $DOMAIN"

if [ ! -f .env.prod ]; then
  echo "==> Generating .env.prod with fresh secrets ..."
  DB_PASS="$(openssl rand -hex 16)"
  cat > .env.prod <<EOF
DOMAIN=${DOMAIN}
ACME_EMAIL=admin@${DOMAIN}
app_name=Tennis Match Predictor API
database_url=postgresql://postgres:${DB_PASS}@db:5432/tennis_predictor
secret_key=$(openssl rand -hex 32)
algorithm=HS256
access_token_expire_minutes=30
admin_token=$(openssl rand -hex 24)
cors_origins=https://${DOMAIN}
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${DB_PASS}
POSTGRES_DB=tennis_predictor
EOF
else
  echo "==> .env.prod already exists — keeping current secrets/domain"
  DOMAIN="$(grep -E '^DOMAIN=' .env.prod | cut -d= -f2-)"
fi

echo "==> Building & starting containers (first run takes a few minutes) ..."
docker compose -f docker-compose.prod.yml up -d --build

echo
echo "============================================================"
echo "  Deployed!"
echo "    App:  https://${DOMAIN}"
echo "    API:  https://${DOMAIN}/api/players"
echo "  Watch TLS issuance:"
echo "    docker compose -f docker-compose.prod.yml logs -f caddy"
echo "============================================================"
