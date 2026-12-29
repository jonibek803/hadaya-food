#!/bin/bash
# Ubuntu 24.04, root
set -e
cd /opt/hadaya
[ -f config.txt ] || { echo "config.txt yo'q"; exit 1; }
apt-get update
apt-get install -y python3-venv caddy curl
python3 -m venv venv
venv/bin/pip install -q aiogram
HOST="$(curl -4 -fs https://api.ipify.org | tr . -).sslip.io"
sed -i '/^PUBLIC_URL=/d' config.txt
printf '\nPUBLIC_URL=https://%s\n' "$HOST" >> config.txt
printf '%s {\n  reverse_proxy 127.0.0.1:8080\n}\n' "$HOST" > /etc/caddy/Caddyfile
id hadaya >/dev/null 2>&1 || useradd -r hadaya
mkdir -p img
chown -R hadaya /opt/hadaya
chmod 600 config.txt
cat > /etc/systemd/system/hadaya.service <<S
[Unit]
After=network-online.target
Wants=network-online.target
[Service]
User=hadaya
WorkingDirectory=/opt/hadaya
ExecStart=/opt/hadaya/venv/bin/python bot.py
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
S
systemctl daemon-reload
systemctl restart caddy
systemctl enable hadaya
systemctl restart hadaya
echo "TAYYOR: https://$HOST"
