# Deployment guide

> On a server whose nginx also serves other sites, use [deployment-shared.md](deployment-shared.md) instead.

For the person who runs the server. Read it through once before starting. The first release needs the database steps below. Later releases are short (see the end).

## What has and has not been tested

Tested on a development machine: the backend test suite, the frontend build, every page in the sitemap, and the upgrade in steps 4–6 on a small sample database with the old structure (including restoring its backup).

Not tested: the Docker images, the nginx configuration, a real Celery worker with Redis, real email, payments, SMS, the AI assistant with a real key, and your live database. **Use a staging server first**, loaded with a copy of the live database, and only then do the live site.

On staging, use test keys for payments and turn off real email (`EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`), or real patients may receive reminders.

## Before you start

Accounts and values you need:

| Setting | File | Needed for |
|---|---|---|
| `DJANGO_SECRET_KEY` | `backend/.env` | Everything. Keep the live value: changing it signs everyone out. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | `backend/.env` and the root `.env` | Database. Must match in both files. |
| `INTERNAL_API_KEY` | `backend/.env` and the root `.env` | Lets the website server read the API without a visitor's rate limit. Same long random value in both. Create one with `openssl rand -hex 32`. |
| `ALLOWED_HOSTS` | `backend/.env` | Must include `backend` and `api.nepaldental.com`. |
| `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS` | `backend/.env` | Links in emails, browser access. |
| `NUM_PROXIES` | `backend/.env` | `1` with nginx only, `2` with Cloudflare in front of nginx. Wrong values break rate limits. |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | `backend/.env` | Sign-up codes, password resets, booking emails. |
| `OPENAI_API_KEY` | `backend/.env` | AI assistant. |
| `KHALTI_*`, `ESEWA_*`, `STRIPE_*` | `backend/.env` | Payments. |
| `SMS_API_KEY` | `backend/.env` | Text messages. |
| `SENTRY_DSN` | `backend/.env` | Error reports. |
| `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_WS_URL`, `NEXT_PUBLIC_SITE_URL` | root `.env` | Built into the pages. A change needs a rebuild. |

Leave a value **empty** if you do not have it. Do not leave the example text in place: the software would treat it as a real key.

TLS certificates: nginx expects `nepaldental.crt`, `nepaldental.key`, `api.nepaldental.crt` and `api.nepaldental.key` in `nginx/ssl/`.

The admin at `https://api.nepaldental.com/admin/` accepts only the addresses listed under `location /admin/` in `nginx/conf.d/nepaldental.conf`, at present only the server itself. Add `allow <your office or VPN address>;` above `deny all;`.

## First release

Commands run from the project folder on the server (`/opt/nepaldental`). They assume the database user is `postgres` and the database `nepaldental`; change them if yours differ.

> **Do not run `scripts/deploy.sh`, `docker compose up` or the CI deploy job before step 5 is done.** Each of them runs all migrations at once, which stops with `relation "accounts_users" already exists` because the live tables were made without the migration files that are now in the project.

### 1. Record the current state and stop the site

```bash
cd /opt/nepaldental
export B=~/nepaldental-backup-$(date +%F-%H%M) && mkdir -p "$B"
git rev-parse HEAD > "$B/commit.txt"
git status --short > "$B/git-status.txt"
git diff HEAD --binary > "$B/server-changes.patch"
docker compose images > "$B/images.txt"
for s in backend daphne celery_worker celery_beat frontend; do
  c=$(docker compose ps -aq $s); [ -n "$c" ] && docker tag "$(docker inspect -f '{{.Image}}' $c)" nepaldental-$s:before
done
docker compose stop backend daphne celery_worker celery_beat
```

Stopping first matters: the backend folder is mounted into the containers, so running containers would pick up half of the new code.

### 2. Back up

```bash
docker compose exec -T db pg_dump -U postgres -Fc nepaldental > "$B/db.dump"
docker run --rm --volumes-from nepaldental_backend alpine tar czf - -C /app media > "$B/media.tar.gz"
cp -a backend/.env "$B/backend.env"; [ -f .env ] && cp -a .env "$B/root.env"
cp -a nginx "$B/nginx"
tar czf "$B/migrations.tar.gz" backend/apps/*/migrations 2>/dev/null
chmod -R go-rwx "$B"
ls -lh "$B"
```

Check that `db.dump` is not empty, then copy the folder to another machine. It contains patient data and passwords, so keep it private. Test the restore on staging ([backup-and-recovery.md](backup-and-recovery.md)).

### 3. Bring in the new code

The server may hold its own migration files that git does not know about. They are saved in `migrations.tar.gz`; move them away so they do not clash:

```bash
git status --short backend/apps          # look before removing anything
git clean -n backend/apps/*/migrations   # lists what would go; must show only migration files
git clean -fd backend/apps/*/migrations
git pull origin main
docker compose build backend daphne celery_worker celery_beat frontend
```

If `git pull` complains about local changes, stop and compare them with `server-changes.patch`. Do not discard them unseen.

### 4. Check that the live database has the expected structure

This makes an empty comparison database with the old structure and compares it with the live one.

```bash
APPS="accounts users clinics dentists appointments payments reviews ai_assistant notifications emergency blog chat uploads admin_panel"
docker compose exec -T db createdb -U postgres nd_compare
for a in $APPS; do
  docker compose run --rm -T -e DB_NAME=nd_compare backend python manage.py migrate $a 0001 < /dev/null
done

cat > "$B/schema.sql" <<'SQL'
SELECT table_name, column_name, data_type, character_maximum_length, is_nullable
FROM information_schema.columns WHERE table_schema = 'public'
AND table_name ~ '^(accounts|users|clinics|dentists|appointments|payments|reviews|ai|notifications|emergency|blog|chat|uploads|admin_panel)_'
ORDER BY table_name, column_name;
SQL
docker compose exec -T db psql -U postgres -At nepaldental < "$B/schema.sql" > "$B/live.txt"
docker compose exec -T db psql -U postgres -At nd_compare < "$B/schema.sql" > "$B/expected.txt"
diff "$B/live.txt" "$B/expected.txt" && echo SAME
docker compose exec -T db dropdb -U postgres nd_compare
```

- **SAME**: go on.
- **Any difference**: stop. A developer must first bring the live table to the expected structure, or adjust the migration. Marking a migration as done when the table differs causes errors later. If the live database has *no* tables yet, skip step 5.

### 5. Mark the existing tables as already created

```bash
for a in $APPS; do
  docker compose run --rm -T backend python manage.py migrate --fake $a 0001 < /dev/null
done
```

Each app prints `0001_initial... FAKED`, or that there is nothing to apply if the server already had a migration of that name. Do **not** do this for `directory`: its tables are new.

### 6. Upgrade the database and load the starting content

```bash
docker compose run --rm -T backend python manage.py migrate --noinput
docker compose run --rm -T backend python manage.py migrate --check && echo UP TO DATE
docker compose run --rm -T backend python manage.py setup_roles
docker compose run --rm -T backend python manage.py seed_directory
docker compose run --rm -T backend python manage.py import_osm
```

Existing active clinics, dentists and published articles stay public at the same addresses. What the last two commands add is **not public**: treatments, articles and pages arrive as drafts, clinics as "Pending review" and "Unverified". Both can be run again safely; they add only what is missing. `import_osm` reads a file in the project, not the internet.

Create an administrator if there is none:

```bash
docker compose run --rm backend python manage.py createsuperuser
```

### 7. Check nginx and start

```bash
docker compose up -d
docker compose exec nginx nginx -t && docker compose restart nginx
docker compose ps
docker compose logs --tail=50 backend celery_worker frontend
```

### 8. Publish the content

New pages (treatments, places, privacy policy and so on) stay empty or hidden until someone reviews and publishes the drafts. Order that works well:

1. **Site configuration**: contact details.
2. **Pages**: privacy policy and terms, after a lawyer has read them.
3. **Treatments**, then **Blog Posts**, after a dentist has read them.
4. **Clinics**: check in batches, then "Approve and publish".
5. **Prices**: check each at its source, then publish.

Do as much of this as you can on staging, where nobody sees a half-filled site.

### 9. Check the live site

- [ ] Home, a clinic, a treatment, a place and an article open, on a phone too
- [ ] Old addresses still work, such as `/best-dental-clinic-kathmandu`
- [ ] `/robots.txt` and `/sitemap.xml` show `https://nepaldental.com`
- [ ] A test appointment request appears in the admin; delete it afterwards
- [ ] Registering sends a code by email (this proves Celery and email work)
- [ ] `/admin/` opens from your address and is refused from a phone on mobile data
- [ ] `https://api.nepaldental.com/media/clinics/verification/` is refused
- [ ] If payments are on: one small real payment, then refund it

## Things that change with this release

- **Emails start being sent.** Background jobs used to go to a queue no worker read, so codes, password resets and reminders never left. New jobs go to the right queue. Old ones may still sit in Redis under the name `celery`; they are out of date and nothing will send them. To remove them: `docker compose exec redis redis-cli DEL celery`.
- **Django moves from 4.2 to 5.2 LTS**, with its own small migrations included in step 6.
- **The CI deploy job starts only by hand**: GitHub → Actions → CI/CD Pipeline → Run workflow. It also runs `docker system prune -f`, which can remove unused images. The `:before` tags protect the old ones.

## Going back

Do this if the site cannot be fixed quickly. Anything entered since the backup is lost, so export new appointments and requests first if you can.

```bash
cd /opt/nepaldental          # B = the backup folder from step 1
docker compose stop backend daphne celery_worker celery_beat frontend
docker compose exec -T db pg_dump -U postgres -Fc nepaldental > "$B/db-after-release.dump"
git checkout "$(cat "$B/commit.txt")"
[ -s "$B/server-changes.patch" ] && git apply "$B/server-changes.patch"
tar xzf "$B/migrations.tar.gz"
cp -a "$B/backend.env" backend/.env; [ -f "$B/root.env" ] && cp -a "$B/root.env" .env

docker compose exec -T db dropdb -U postgres nepaldental
docker compose exec -T db createdb -U postgres nepaldental
docker compose exec -T db pg_restore -U postgres --no-owner -d nepaldental < "$B/db.dump"

for s in backend daphne celery_worker celery_beat frontend; do
  docker tag nepaldental-$s:before "$(docker compose config --images $s | head -1)"
done
docker compose up -d --no-build
```

Rehearse this on staging as well. `docker compose config --images <service>` needs a recent Docker Compose; if yours refuses it, rebuild from the old code with `docker compose build`.

## Later releases

```bash
# back up first: see backup-and-recovery.md
docker compose stop backend daphne celery_worker celery_beat
git pull origin main
docker compose build backend daphne celery_worker celery_beat frontend
docker compose run --rm -T backend python manage.py migrate --noinput
docker compose run --rm -T backend python manage.py setup_roles
docker compose up -d
```

`setup_roles` resets the five staff roles to the permissions in the code. Skip it if you have changed those roles by hand.
