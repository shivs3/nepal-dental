# Backup and recovery guide

For the person who runs the server. Nothing backs up automatically until you set up the script below.

## What to back up

| What | Where | How often |
|---|---|---|
| Database | `nepaldental` in the `db` container | Daily, and before every release |
| Uploaded files | `media_files` volume (or the S3 bucket if `USE_S3=True`) | Daily |
| Settings and certificates | `backend/.env`, `.env`, `nginx/` | After each change |
| Code | Git | Already there |

Redis holds only the cache, sign-in sessions and waiting jobs, so it does not need a backup.

## Daily script

Save as `/opt/backup-nepaldental.sh`, make it executable, and run it from cron (`30 2 * * * /opt/backup-nepaldental.sh`).

```bash
#!/bin/bash
set -euo pipefail
umask 077
cd /opt/nepaldental
D=/var/backups/nepaldental/$(date +%F)
mkdir -p "$D"
docker compose exec -T db pg_dump -U postgres -Fc nepaldental > "$D/db.dump"
docker compose exec -T db pg_restore --list < "$D/db.dump" > /dev/null   # fails if the file is damaged
docker run --rm --volumes-from nepaldental_backend alpine tar czf - -C /app media > "$D/media.tar.gz"
cp backend/.env "$D/backend.env"
[ -f .env ] && cp .env "$D/root.env"
find /var/backups/nepaldental -mindepth 1 -maxdepth 1 -type d -mtime +14 -exec rm -rf {} +
```

This keeps 14 days on the server. Also copy each day's folder to another place, encrypted: a backup on the same disk does not survive losing the server. The files hold patient data and passwords.

## Restore the database

```bash
cd /opt/nepaldental
docker compose stop backend daphne celery_worker celery_beat
docker compose exec -T db pg_dump -U postgres -Fc nepaldental > before-restore.dump   # keep what is there now
docker compose exec -T db dropdb -U postgres nepaldental
docker compose exec -T db createdb -U postgres nepaldental
docker compose exec -T db pg_restore -U postgres --no-owner -d nepaldental < /var/backups/nepaldental/DATE/db.dump
docker compose up -d
```

The code must be the same version as when the backup was made, or newer. Newer code upgrades the database when it starts.

## Restore uploaded files

```bash
docker run --rm -i --volumes-from nepaldental_backend alpine tar xzf - -C /app < /var/backups/nepaldental/DATE/media.tar.gz
```

This adds files and overwrites those with the same name. It does not delete newer ones.

## New server

Install Docker, clone the project, put back `backend/.env`, `.env` and `nginx/ssl/`, run `docker compose up -d db`, restore the database, run `docker compose build` and `docker compose up -d`, restore the files, then point the domain at the new address.

## Test it

Every three months, restore the latest backup on staging, open a clinic page and sign in to the admin. Write down the date and how long it took.
