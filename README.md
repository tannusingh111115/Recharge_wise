# RechargeWise

**Your needs. Your budget. Your best recharge.**

RechargeWise is a personalised telecom recharge and digital subscription recommendation platform for users in India. It compares plans from major Indian telecom operators (Reliance Jio, Bharti Airtel, Vodafone Idea, BSNL) and digital services (OTT, music, AI, design, productivity, cloud storage) based on individual budgets, usage, preferences, and existing subscriptions.

## Key Features

- **Personalised Recommendation Engine**: Eligibility filtering (budget, validity, data, circle, 5G, operator) with configurable weighted 0–100 scoring, subscription overlap detection, and transparent explanations across 8 categories.
- **Bundle vs Separate Subscription Optimiser**: Compares telecom bundle plans against buying a cheaper recharge + standalone subscriptions over equivalent time periods (30, 84, or 365 days).
- **Telecom Plan Explorer & 4-Plan Comparison**: Search, multi-facet filter, sort, save plans, and compare up to 4 plans side-by-side with exact subscription tier details.
- **Digital Subscription Catalogue & Personal Inventory**: Track owned subscriptions, tiers, renewal dates, and intent (`continue`, `replace`, `cancel`).
- **Automated Data Pipeline & Admin Control Center**: Adapter-based daily sync (4:30 AM IST via Celery Beat / management command), >35% price-change anomaly flagging, failure-safe record preservation, CSV/JSON import, plan history, and system health monitoring.
- **Security & Privacy**: JWT auth, PBKDF2 password hashing, email verification & password reset flows, role-based access control, DPDP-aligned data export and account deletion.
- **Responsive PWA & Themes**: Light, Dark, and System Default themes, mobile-first layout, and installable PWA manifest + service worker.

## Architecture

- **Backend (`backend/`)**: Django 5 + Django REST Framework + SimpleJWT + drf-spectacular (OpenAPI/Swagger at `/api/docs/`) + Celery & Celery Beat. SQLite for local dev/testing; PostgreSQL via `DATABASE_URL` in production.
- **Frontend (`frontend/`)**: React 18 + TypeScript + Vite + Tailwind CSS + React Router + Lucide Icons.

## Local Development

### 1. Backend
```powershell
cd backend
python -m venv .venv
# Activate or run directly:
.venv\bin\python.exe manage.py migrate
.venv\bin\python.exe manage.py seed_rechargewise
.venv\bin\python.exe manage.py runserver 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API docs are at `http://127.0.0.1:8000/api/docs/`.

### Demonstration Accounts (Local Seeding Only)
- **Demo User**: `demo@rechargewise.local` / `RechargeWise!Demo2026`
- **Demo Admin**: `admin@rechargewise.local` / `RechargeWise!Admin2026`

*(Override `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` in `.env` before deploying.)*

## Production Deployment

1. Copy `.env.example` to `.env` and set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `POSTGRES_PASSWORD`, `CORS_ALLOWED_ORIGINS`, and SMTP settings.
2. Run with Docker Compose:
   ```bash
   docker compose up -d --build
   docker compose exec backend python manage.py migrate
   docker compose exec backend python manage.py seed_rechargewise
   ```
3. External operator/TRAI/subscription APIs: configure `JIO_FEED_URL`, `AIRTEL_FEED_URL`, `VI_FEED_URL`, `BSNL_FEED_URL`, `TRAI_API_ENDPOINT`, etc. in `.env` when authorised partner feeds are available, or use the Admin CSV/JSON Import workflow.
