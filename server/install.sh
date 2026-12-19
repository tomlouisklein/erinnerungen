#!/bin/sh
# Installs or updates the sync service on the web server. Run there with sudo, from this folder:
#   sudo sh install.sh <site-config-file>
# First run creates the upload key (/etc/erinnerungen/env and config.js) and the admin password.
set -eu
SITE=${1:?usage: install.sh /etc/nginx/sites-available/<site>}
WEB=/var/www/$(basename "$SITE")/erinnerungen

install -d -m 755 /opt/erinnerungen /etc/erinnerungen
install -m 644 server.py /opt/erinnerungen/server.py
install -m 644 erinnerungen.service /etc/systemd/system/erinnerungen.service

if [ ! -f /etc/erinnerungen/env ]; then
  KEY=$(openssl rand -hex 24)
  printf 'UPLOAD_KEY=%s\n' "$KEY" > /etc/erinnerungen/env
  chmod 600 /etc/erinnerungen/env
  printf "window.ERINNERUNGEN_KEY = '%s';\n" "$KEY" > "$WEB/config.js"
  chown www-data:www-data "$WEB/config.js"
fi
if [ ! -f /etc/erinnerungen/htpasswd ]; then
  PW=$(openssl rand -base64 12 | tr -d '/+=')
  printf 'tom:%s\n' "$(openssl passwd -apr1 "$PW")" > /etc/erinnerungen/htpasswd
  chown root:www-data /etc/erinnerungen/htpasswd; chmod 640 /etc/erinnerungen/htpasswd
  echo "ADMIN LOGIN: user tom, password $PW  (shown only once)"
fi

if ! grep -q '>>> erinnerungen sync' "$SITE"; then
  cp "$SITE" "/etc/erinnerungen/site-backup-$(date +%Y%m%d-%H%M%S)"
  # insert right after the first server_name line (the HTTPS server block)
  awk 'FNR==NR { block = block $0 "\n"; next }
       !done && /server_name/ { print; printf "%s", block; done=1; next } { print }' nginx.conf "$SITE" > /tmp/erinnerungen-site
  cat /tmp/erinnerungen-site > "$SITE"; rm /tmp/erinnerungen-site
fi
nginx -t
systemctl daemon-reload
systemctl enable --now erinnerungen
systemctl restart erinnerungen
systemctl reload nginx
echo "installed"
