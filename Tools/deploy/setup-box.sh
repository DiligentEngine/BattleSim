#!/usr/bin/env bash
# Sets up a fresh Ubuntu 24.04 box (run once, as root) to host the battle server behind nginx:
#   ssh root@<box> 'bash -s' < Tools/deploy/setup-box.sh "<deploy user's public key>"
# What it makes: 1 GB of swap; the `battlesim` user the server runs as, its data in
# /var/lib/battlesim (profiles.json); the `deploy` user the pipeline logs in as, owning
# /opt/battlesim (releases/, current -> the live one) and allowed only to restart the service;
# the battlesim systemd service; nginx serving diligentengine.net (and www) from
# /var/www/diligentengine, the web game on playbattlesim.diligentengine.net from
# /var/www/playbattlesim/current (owned by deploy), and passing battlesim.diligentengine.net's
# WebSockets to port 7420; Let's Encrypt certificates for all four with HTTP sent to HTTPS (renewed by certbot's timer);
# a firewall open to SSH, HTTP and HTTPS only.
set -euo pipefail
DEPLOY_KEY="${1:?give the public key of the deploy user}"
SITE=diligentengine.net
GAME=battlesim.diligentengine.net
PLAY=playbattlesim.diligentengine.net
export DEBIAN_FRONTEND=noninteractive

if ! swapon --show | grep -q /swapfile; then
  fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q /swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
apt-get update -qq
apt-get install -y -qq nginx certbot python3-certbot-nginx ufw netcat-openbsd >/dev/null

id battlesim >/dev/null 2>&1 || useradd --system --home /var/lib/battlesim --shell /usr/sbin/nologin battlesim
id deploy >/dev/null 2>&1 || useradd --create-home --shell /bin/bash deploy
mkdir -p /opt/battlesim/releases /var/lib/battlesim /var/www/diligentengine /var/www/playbattlesim/releases
chown -R deploy:deploy /opt/battlesim /var/www/playbattlesim
chown battlesim:battlesim /var/lib/battlesim && chmod 750 /var/lib/battlesim
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
echo "$DEPLOY_KEY" > /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys && chmod 600 /home/deploy/.ssh/authorized_keys

cat > /etc/systemd/system/battlesim.service <<'UNIT'
[Unit]
Description=BattleSim battle server
After=network-online.target
Wants=network-online.target
ConditionPathExists=/opt/battlesim/current/BattleSim.Server

[Service]
User=battlesim
Group=battlesim
WorkingDirectory=/var/lib/battlesim
ExecStart=/opt/battlesim/current/BattleSim.Server --port 7420 --profiles /var/lib/battlesim/profiles.json
Restart=always
RestartSec=3
Environment=DOTNET_gcServer=0
Environment=DOTNET_GCHeapHardLimit=0x10000000
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/battlesim
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable battlesim >/dev/null 2>&1

cat > /etc/sudoers.d/deploy-battlesim <<'SUDO'
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart battlesim, /usr/bin/systemctl is-active battlesim, /usr/bin/journalctl -u battlesim *
SUDO
chmod 440 /etc/sudoers.d/deploy-battlesim && visudo -cf /etc/sudoers.d/deploy-battlesim

[ -f /var/www/diligentengine/index.html ] || cat > /var/www/diligentengine/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Diligent Engine</title></head>
<body><h1>Diligent Engine</h1><p><a href="https://github.com/DiligentEngine">github.com/DiligentEngine</a></p></body></html>
HTML

cat > /etc/nginx/sites-available/diligentengine <<NGX
server {
    listen 80;
    listen [::]:80;
    server_name $SITE www.$SITE;
    root /var/www/diligentengine;
    index index.html;
    location / { try_files \$uri \$uri/ =404; }
}
NGX
cat > /etc/nginx/sites-available/battlesim <<NGX
map \$http_upgrade \$connection_upgrade { default upgrade; '' close; }

server {
    listen 80;
    listen [::]:80;
    server_name $GAME;

    # The battle server: a WebSocket on any path, passed to it on the box's own port 7420.
    location / {
        proxy_pass http://127.0.0.1:7420;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection \$connection_upgrade;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        # A player may wait a while for an opponent or a turn: keep quiet sockets open an hour.
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
}
NGX
cat > /etc/nginx/sites-available/playbattlesim <<NGX
server {
    listen 80;
    listen [::]:80;
    server_name $PLAY;

    # The game's web build: the live release is the folder \`current\` links to (install-web.sh).
    root /var/www/playbattlesim/current;
    index index.html;

    gzip on;
    # The export ships each file gzipped beside it: those are sent as they are.
    gzip_static on;
    gzip_types application/wasm application/javascript application/json application/octet-stream text/css text/plain;
    gzip_min_length 1024;

    location / { try_files \$uri \$uri/ =404; }
    # The page itself is never cached, so a new release is seen at once; the rest may be.
    location = /index.html { add_header Cache-Control "no-cache"; }
    location ~* \.(wasm|js|dat|pak|bin|json)\$ { add_header Cache-Control "public, max-age=300"; }
}
NGX
ln -sf /etc/nginx/sites-available/playbattlesim /etc/nginx/sites-enabled/playbattlesim
ln -sf /etc/nginx/sites-available/diligentengine /etc/nginx/sites-enabled/diligentengine
ln -sf /etc/nginx/sites-available/battlesim /etc/nginx/sites-enabled/battlesim
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

ufw allow OpenSSH >/dev/null; ufw allow 'Nginx Full' >/dev/null; ufw --force enable >/dev/null

# No email given: no expiry mail, but certbot's timer renews them.
certbot --nginx --non-interactive --agree-tos --register-unsafely-without-email --redirect \
  -d "$SITE" -d "www.$SITE" -d "$GAME" -d "$PLAY"
