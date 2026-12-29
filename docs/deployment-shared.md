# Running on a server with other sites

For the person who runs the server. Use this instead of [deployment.md](deployment.md) when nginx on the server already serves other sites. It uses its own database, Redis and containers, and touches nothing else except one nginx file.

| What | Where |
|---|---|
| Project | `/var/www/SHIV/nepal-dental` |
| Containers | `deploy/docker-compose.shared.yml` (project name `nepaldental`) |
| nginx site | `/etc/nginx/sites-available/nepal-dental`, copied from `deploy/nginx-shared.conf` |
| Settings and passwords | `.env` and `backend/.env` (not in git) |
| Uploads, logs, admin addresses | `data/` (not in git) |
| Ports, reachable from the server only | 3070 website, 8070 API, 8071 live chat |

Commands below run from the project folder, with:

```bash
cd /var/www/SHIV/nepal-dental
dc() { docker compose -f deploy/docker-compose.shared.yml --env-file .env "$@"; }
```

## Going live

1. In the DNS settings, point `nepaldental.com`, `www` and `api` to this server (DNS only, not proxied).
2. When all three answer with the new address, run `./deploy/enable-https.sh`.

## Opening the admin

`https://api.nepaldental.com/admin/` accepts only the addresses in `data/admin-allow.inc`. Add a line such as `allow 203.0.113.7;`, then run `nginx -t && systemctl reload nginx`.

## Back up

```bash
mkdir -p /root/nepaldental-backups && chmod 700 /root/nepaldental-backups
dc exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > /root/nepaldental-backups/db-$(date +%F-%H%M).dump
tar czf /root/nepaldental-backups/media-$(date +%F-%H%M).tar.gz -C data media
```

Copy the files to another machine.

## Later releases

Back up first. Images are built by a separate builder with a memory limit, so a build cannot starve the other sites.

```bash
docker tag nepaldental-backend:latest nepaldental-backend:before
docker tag nepaldental-frontend:latest nepaldental-frontend:before
git pull
./deploy/build.sh
dc run --rm -T backend python manage.py migrate --noinput
dc run --rm -T backend python manage.py collectstatic --noinput
dc up -d
```

To go back to the previous images: `TAG=before dc up -d`. If the release changed the database, restore the backup too.

Never run `docker system prune` here: it affects the other sites' images as well.
