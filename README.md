# NepalDental.com

A directory for Nepal where people find dental clinics, compare treatments and published prices, read about dental health and ask for an appointment.

A request is not a confirmed appointment until the clinic confirms it. A clinic is marked verified only after a person has checked it.

## Documentation

| Guide | For |
|---|---|
| [Deployment](docs/deployment.md) | Server administrator. **Read before the first release.** |
| [Backup and recovery](docs/backup-and-recovery.md) | Server administrator |
| [Architecture](docs/architecture.md), [Database](docs/database.md), [API](docs/api.md) | Developers |
| [Audit](docs/audit.md) | Owner, developers |
| [Admin](docs/admin-guide.md) | Staff |
| [Content](docs/cms-guide.md) | Writers and editors |
| [Clinic data](docs/data-pipeline.md) | Researchers |
| [Clinic registration](docs/clinic-registration.md) | Clinics |
| [SEO](docs/seo.md) | Marketing |

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 5.2 LTS, Django REST Framework, JWT |
| Live updates | Django Channels |
| Frontend | Next.js 15, React 18, TypeScript, Tailwind CSS |
| Database | PostgreSQL 16 |
| Cache and jobs | Redis 7, Celery |
| AI assistant | OpenAI API (optional) |
| Payments | Khalti, eSewa, Stripe |
| Deployment | Docker Compose, nginx, Gunicorn, Daphne |

## Project Structure

```
nepal-dental/
├── backend/                    # Django monolithic backend
│   ├── apps/
│   │   ├── accounts/           # Auth, JWT, OTP, OAuth
│   │   ├── users/              # Patient profiles, medical history
│   │   ├── clinics/            # Clinic listings, services, verification
│   │   ├── dentists/           # Dentist profiles, availability
│   │   ├── appointments/       # Booking, slots, scheduling
│   │   ├── payments/           # Khalti, eSewa, Stripe integration
│   │   ├── reviews/            # Ratings, reviews, moderation
│   │   ├── ai_assistant/       # AI chat, symptom checker
│   │   ├── notifications/      # Push, email, SMS, WebSocket
│   │   ├── directory/          # Places, treatments, prices, sources, search, website content
│   │   ├── search/             # Older search addresses
│   │   ├── emergency/          # Emergency clinics
│   │   ├── blog/               # CMS, SEO articles
│   │   ├── dashboard/          # Analytics for all roles
│   │   ├── chat/               # Real-time messaging
│   │   ├── uploads/            # File management
│   │   └── admin_panel/        # Super admin tools
│   ├── config/
│   │   ├── settings/           # base, local, development, production
│   │   ├── urls.py
│   │   ├── asgi.py             # WebSocket entry point
│   │   └── celery.py
│   └── utils/                  # Shared base models, permissions, pagination
│
├── frontend/                   # Next.js 15 App Router frontend
│   └── src/
│       ├── app/                # Pages (App Router)
│       ├── components/         # UI components
│       ├── lib/                # API client, utilities
│       ├── hooks/              # Custom React hooks
│       ├── store/              # Zustand state management
│       └── types/              # TypeScript interfaces
│
├── nginx/                      # NGINX reverse proxy config
├── scripts/                    # Deploy, DB init, supervisor
├── .github/workflows/          # GitHub Actions CI/CD
├── docker-compose.yml          # Production
└── docker-compose.dev.yml      # Development
```

---

## Run it on your computer

The short way needs PostgreSQL, Python 3.12 and Node.js 20, but not Docker or Redis. See "Local development" in [docs/architecture.md](docs/architecture.md#local-development).

With Docker:

```bash
cp backend/.env.example backend/.env.development     # fill in what you have, empty the rest
docker compose -f docker-compose.dev.yml up -d
docker compose -f docker-compose.dev.yml exec backend python manage.py migrate
docker compose -f docker-compose.dev.yml exec backend python manage.py createsuperuser
```

| Service | Address |
|---|---|
| Website | http://localhost:3000 |
| API | http://localhost:8000/api/v1/ |
| API documentation | http://localhost:8000/api/docs/ |
| Admin | http://localhost:8000/admin/ |

## Tests

```bash
cd backend && DJANGO_SETTINGS_MODULE=config.settings.local python manage.py test
cd frontend && npx tsc --noEmit && npm run lint && npm run build
```

---

## Design System

| Token | Value | Usage |
|---|---|---|
| Primary | `#10B981` | CTAs, highlights, active states |
| Secondary | `#34D399` | Hover states, badges |
| Background | `#F0FDF4` | Page background |
| Text | `#1F2937` | Body text |
| Accent | `#06B6D4` | Links, tags, secondary CTAs |
| Font | Inter | All text |

---

## Environment variables

See `backend/.env.example`, `frontend/.env.example` and the table in [docs/deployment.md](docs/deployment.md#before-you-start). Leave a value empty if you do not have it.

## Data

Clinic listings include data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the ODbL, and from the [Overture Maps Foundation](https://overturemaps.org), under CDLA-Permissive-2.0.

---

## License

MIT License — Copyright 2024 NepalDental.com
