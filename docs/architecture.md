# Architecture

For developers. See also [database.md](database.md), [api.md](api.md) and [audit.md](audit.md).

## Overview

```
Visitor ─► nginx ─┬─ nepaldental.com ─────► Next.js 15 (port 3000)
                  │                             │ server-side reads, X-Internal-Key
                  └─ api.nepaldental.com ─► Django 5.2, Gunicorn (8000) ◄┘
                                        └─► Daphne, WebSockets (8001)
                         Django ─► PostgreSQL 16, Redis 7 ◄─ Celery worker and beat
```

One Django project with many apps, and one Next.js site. The existing structure was kept: it fits the size of the project, and the new directory needed one more app, not a new platform.

## Backend (`backend/`)

| App | Does |
|---|---|
| `directory` | Places, treatments, prices, sources, verification history, duplicates, clinic submissions, appointment requests, FAQs, pages, homepage, redirects, site configuration, search, import and export |
| `clinics`, `dentists` | Listings and profiles, approval of what clinics send |
| `appointments` | Bookings with a clinic that has an account, slots, reminders |
| `blog` | Articles, categories, comments, revisions |
| `accounts`, `users` | Sign-in, codes, profiles, medical history, audit log |
| `payments`, `reviews`, `notifications`, `chat`, `emergency`, `uploads`, `ai_assistant`, `dashboard`, `admin_panel`, `search` | As named. `search` keeps the older search addresses working on the new search code. |

Useful files in `apps/directory/`: `search.py` (filters and sorting), `intent.py` (turns "cheap root canal in Lalitpur" into filters, with rules and no AI), `importing.py`, `tabular.py`, `dedupe.py`, `submissions.py`, `roles.py`.

### Two ways to ask for an appointment

| | Appointment request | Booking |
|---|---|---|
| Page | `/request-appointment` | `/book` |
| Account | Not needed | Needed |
| Works for | Any published clinic | Clinics with an account, public dentists and "accepts online requests" |
| Result | Saved, and the visitor sends a prepared WhatsApp or email message | A slot is held as "pending" |

Neither is a confirmed appointment until the clinic confirms.

### Background jobs

| Job | When |
|---|---|
| Reminders 24 hours and 1 hour before | Every 30 minutes |
| Recalculate clinic ratings | Every 4 hours |
| Check pending payments | Every 15 minutes |
| Delete expired codes | 02:00 |

Jobs must use a queue the worker listens to (`default`, `appointments`, `payments`, `notifications`). A test checks this. `cleanup_old_conversations`, which deletes anonymous AI chats older than 30 days, exists but is not scheduled: whether to delete them is the owner's decision.

## Frontend (`frontend/src/`)

`app/` holds the routes, `components/` the parts, `lib/server.ts` the server-side reads, `lib/api.ts` the browser reads, `lib/seo.ts` titles and canonicals.

| Route | Page |
|---|---|
| `/`, `/clinics`, `/clinics/[slug]` | Home, search, clinic |
| `/dental-clinics`, `/dental-clinics/[location]` | Places |
| `/treatments`, `/treatments/[slug]`, `/treatments/[slug]/[location]` | Treatments, also by place |
| `/dental-cost-guide`, `/blog`, `/blog/[slug]`, `/dentists`, `/dentists/[slug]` | Prices, articles, dentists |
| `/request-appointment`, `/book`, `/emergency`, `/ai-assistant` | Actions |
| `/for-clinics`, `/for-clinics/register` | Add, claim, correct or remove a listing |
| `/login`, `/register`, `/dashboard/patient`, `/dashboard/clinic` | Accounts |
| Anything else | Pages from the admin, then redirects, then "not found" |

Public pages are built on the server for each visit, so changes made in the admin appear without a new build. Some shared data is held in a short cache.

## Security

- Rate limits per visitor: 100 general requests an hour without an account, 3,000 public reads, 10 form submissions, 20 sign-in attempts, 30 AI questions. nginx adds its own.
- Uploads are checked by type and size. Private files (verification documents, chat files, medical history, patient documents, invoices) are reached only through signed links that last an hour. nginx refuses their direct addresses.
- Clinics' changes to descriptions, prices, photos and logos wait for approval.
- Changes to verification status are recorded with who and when. Changes made in the admin are kept in each record's history.
- HTTPS is forced, with HSTS. Access logs leave out the query, which can hold searches.
- Analytics load only after consent and receive no typed text, contact details or position.

## Known limits

- Distance is calculated from latitude and longitude with an index on both. That is enough for thousands of clinics; PostGIS is available if it ever is not.
- Map tiles come from OpenStreetMap's own servers, which are for modest traffic. Set `NEXT_PUBLIC_MAP_TILE_URL` to a paid provider when visits grow.
- Anyone holding the private link (UUID) of an anonymous emergency request can see its status.
- Pillow has one published security notice (GHSA-rr9w-vmjp-9cg9) without a fixed version when last checked. Update when one appears.
- The generated API schema at `/api/schema/` is incomplete for some older endpoints.
- The interface is in English. Treatment names and search also understand Nepali, but there are no Nepali pages yet.

## Local development

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
createdb nepaldental_dev
cd backend && export DJANGO_SETTINGS_MODULE=config.settings.local
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py setup_roles
../.venv/bin/python manage.py seed_directory --publish     # development only
../.venv/bin/python manage.py import_osm --publish         # development only
../.venv/bin/python manage.py createsuperuser
../.venv/bin/python manage.py runserver
```

In a second terminal: `cd frontend && npm install && npm run dev`, with `NEXT_PUBLIC_API_URL=http://localhost:8000`, `INTERNAL_API_URL=http://localhost:8000` and `NEXT_PUBLIC_SITE_URL=http://localhost:3000` in `frontend/.env.local`.

`config.settings.local` needs neither Docker nor Redis; emails are printed in the terminal.

Tests: `python manage.py test` in `backend/`; `npx tsc --noEmit`, `npm run lint` and `npm run build` in `frontend/`.
