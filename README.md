# NepalDental.com

**AI-Powered Dental Appointment Booking & Clinic Discovery Platform for Nepal**

> Find the best dental clinic near you based on location, budget, specialty, and real patient reviews. Book instantly. Powered by AI.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python Django 4.2 (Monolithic, 16 apps) |
| **API** | Django REST Framework + JWT Auth |
| **Realtime** | Django Channels + WebSockets |
| **Frontend** | Next.js 15 + TypeScript + Tailwind CSS + ShadCN UI |
| **Database** | PostgreSQL 16 + PostGIS |
| **Cache/Queue** | Redis 7 + Celery |
| **AI** | LangChain + OpenAI GPT-4o-mini + ChromaDB |
| **Payments** | Khalti + eSewa + Fonepay + Stripe |
| **Deployment** | Docker Compose + NGINX + Gunicorn + Daphne |

---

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
│   │   ├── search/             # Full-text + geo search
│   │   ├── emergency/          # 24/7 emergency bookings
│   │   ├── blog/               # CMS, SEO articles
│   │   ├── dashboard/          # Analytics for all roles
│   │   ├── chat/               # Real-time messaging
│   │   ├── uploads/            # File management
│   │   └── admin_panel/        # Super admin tools
│   ├── config/
│   │   ├── settings/           # base, development, production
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

## Quick Start (Development)

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for frontend-only dev)
- Python 3.12+ (for backend-only dev)

### 1. Clone and configure
```bash
git clone https://github.com/your-org/nepal-dental.git
cd nepal-dental

cp backend/.env.example backend/.env.development
cp frontend/.env.example frontend/.env
# Edit both .env files with your API keys
```

### 2. Start with Docker Compose (recommended)
```bash
docker-compose -f docker-compose.dev.yml up -d
```

### 3. Run migrations & create superuser
```bash
docker-compose -f docker-compose.dev.yml exec backend python manage.py migrate
docker-compose -f docker-compose.dev.yml exec backend python manage.py createsuperuser
```

### 4. Access
| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000/api/v1/ |
| API Docs | http://localhost:8000/api/docs/ |
| Django Admin | http://localhost:8000/admin/ |
| WebSockets | ws://localhost:8001/ws/ |

---

## Local Development (without Docker)

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

export DJANGO_SETTINGS_MODULE=config.settings.development
python manage.py migrate
python manage.py runserver

# In another terminal — Celery worker
celery -A config worker --loglevel=debug

# In another terminal — Daphne (WebSocket)
daphne -b 0.0.0.0 -p 8001 config.asgi:application
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## Production Deployment (VPS)

### Requirements
- Ubuntu 22.04 LTS VPS (4–8 GB RAM recommended)
- Docker + Docker Compose installed
- Domain pointing to VPS IP

### Deploy
```bash
# On your VPS:
git clone https://github.com/your-org/nepal-dental.git /opt/nepaldental
cd /opt/nepaldental

cp backend/.env.example backend/.env
# Fill in ALL values in backend/.env

# Get SSL certificate (Let's Encrypt)
sudo apt install certbot
certbot certonly --standalone -d nepaldental.com -d www.nepaldental.com -d api.nepaldental.com
cp /etc/letsencrypt/live/nepaldental.com/fullchain.pem nginx/ssl/nepaldental.crt
cp /etc/letsencrypt/live/nepaldental.com/privkey.pem nginx/ssl/nepaldental.key

# Deploy
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

---

## API Documentation

Full Swagger UI available at `/api/docs/` after starting the server.

### Key Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register/` | Patient/Clinic registration |
| `POST` | `/api/v1/auth/login/` | JWT login |
| `POST` | `/api/v1/auth/verify-otp/` | Email/phone verification |
| `GET` | `/api/v1/clinics/` | List/search clinics |
| `GET` | `/api/v1/clinics/{slug}/` | Clinic detail |
| `GET` | `/api/v1/search/?q=&city=&lat=&lng=` | Full search |
| `GET` | `/api/v1/search/nearby/` | Geo search |
| `POST` | `/api/v1/appointments/` | Book appointment |
| `GET` | `/api/v1/appointments/available-slots/` | Get time slots |
| `POST` | `/api/v1/ai/chat/` | AI dental assistant |
| `POST` | `/api/v1/ai/symptom-check/` | Symptom checker |
| `POST` | `/api/v1/payments/khalti/initiate/` | Khalti payment |
| `POST` | `/api/v1/emergency/` | Emergency request |

---

## AI Dental Assistant

The AI assistant uses LangChain + OpenAI GPT-4o-mini with:
- **Conversation memory** — 10-turn sliding window
- **ChromaDB** — Dental knowledge base retrieval (RAG)
- **Urgency classifier** — low/medium/high/emergency
- **Clinic recommender** — matches specialization to verified clinics

> **Disclaimer**: This AI assistant provides informational guidance only and is not a medical diagnosis. Always consult a licensed dentist.

---

## Payment Gateways

| Gateway | Coverage | Use Case |
|---|---|---|
| **Khalti** | Nepal | Primary (most users) |
| **eSewa** | Nepal | Alternative Nepal wallet |
| **Fonepay** | Nepal | Bank/mobile banking |
| **Stripe** | International | Credit/debit cards |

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

## Environment Variables

See `backend/.env.example` and `frontend/.env.example` for full documentation.

**Required for launch:**
- `DJANGO_SECRET_KEY` — 50+ character random string
- `DB_PASSWORD` — PostgreSQL password
- `OPENAI_API_KEY` — For AI assistant
- `KHALTI_SECRET_KEY` — For Nepal payments

---

## License

MIT License — Copyright 2024 NepalDental.com
