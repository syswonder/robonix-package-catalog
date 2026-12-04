#!/bin/bash
# Run on the China server once the DNS A record is live.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo.' >&2; exit 1; }
domain=packages.robonix.cn
python3 - <<'PY'
import socket
addresses = {item[4][0] for item in socket.getaddrinfo('packages.robonix.cn', 80, type=socket.SOCK_STREAM)}
if addresses != {'59.110.140.91'}:
    raise SystemExit(f'DNS is not ready: {addresses}')
PY
certbot certonly --webroot -w /var/www/acme -d "$domain" --non-interactive
config=/etc/nginx/sites-available/packages.robonix.cn
backup=$(mktemp /etc/nginx/sites-available/packages.robonix.cn.backup.XXXXXX)
cp "$config" "$backup"
python3 - "$config" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
if 'listen 443 ssl' not in s:
    s = s.replace('    listen 80;', '''    listen 443 ssl http2;
    ssl_certificate /etc/letsencrypt/live/packages.robonix.cn/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/packages.robonix.cn/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;''', 1)
    s = s.replace('# HTTP bootstrap. Enable TLS after packages.robonix.cn resolves to this host.', '# HTTPS catalog mirror.')
    s += '''
server {
    listen 80;
    server_name packages.robonix.cn;
    location /.well-known/acme-challenge/ { root /var/www/acme; }
    location / { return 301 https://packages.robonix.cn$request_uri; }
}
'''
    p.write_text(s)
PY
if ! nginx -t; then
    cp "$backup" "$config"
    echo "Invalid configuration; restored $backup" >&2
    exit 1
fi
systemctl reload nginx
install -d -m 755 /etc/letsencrypt/renewal-hooks/deploy
cat > /etc/letsencrypt/renewal-hooks/deploy/30-robonix-nginx-reload <<'HOOK'
#!/bin/sh
set -eu
/usr/sbin/nginx -t
/usr/bin/systemctl reload nginx
HOOK
chmod 755 /etc/letsencrypt/renewal-hooks/deploy/30-robonix-nginx-reload
curl --fail --silent --show-error --resolve "$domain:443:59.110.140.91" "https://$domain/api/v1/catalog.json" -o /dev/null
echo "HTTPS enabled: https://$domain"
