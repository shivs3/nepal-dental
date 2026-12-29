#!/bin/bash
# Run once on the server, after nepaldental.com, www and api all point to it.
# Replaces the temporary certificate with a real one from Let's Encrypt.
set -euo pipefail
cd /var/www/SHIV/nepal-dental
certbot certonly --webroot -w data/acme --cert-name nepaldental.com \
  -d nepaldental.com -d www.nepaldental.com -d api.nepaldental.com \
  --deploy-hook "nginx -t && systemctl reload nginx"
ln -sfn /etc/letsencrypt/live/nepaldental.com/fullchain.pem ssl/fullchain.pem
ln -sfn /etc/letsencrypt/live/nepaldental.com/privkey.pem ssl/privkey.pem
nginx -t && systemctl reload nginx
echo "Done: https://nepaldental.com"
