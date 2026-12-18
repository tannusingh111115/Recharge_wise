# RechargeWise

**Your needs. Your budget. Your best recharge.**

RechargeWise is a personalised telecom recharge and digital subscription recommendation platform for users in India. It compares plans from major Indian telecom operators (Reliance Jio, Bharti Airtel, Vodafone Idea, BSNL) and digital services (OTT, music, AI, design, productivity, cloud storage) based on individual budgets, usage, preferences, and existing subscriptions.

## Key Features

- **Personalised Recommendation Engine**: Eligibility filtering (budget, validity, data, telecom circle, 5G, operator) with configurable weighted 0–100 scoring, subscription overlap & tier-rank detection, and transparent explanations across 8 recommendation categories.
- **Bundle vs Separate Subscription Optimiser**: Compares telecom bundle plans against buying a cheaper standalone recharge + separate subscriptions over equivalent periods (30, 84, or 365 days).
- **Telecom Plan Explorer & 4-Plan Comparison**: Search, multi-facet filter, sort, save/unsave plans, view verification history, report inaccuracies, and compare up to 4 plans side-by-side.
- **Digital Subscription Catalogue & Personal Inventory**: Browse exact subscription tiers and track owned subscriptions with renewal/expiry dates and intent (`continue`, `replace`, `cancel`).
- **Automated Data Pipeline & Admin Control Center**: Adapter-based daily sync (4:30 AM IST via Celery Beat or `python manage.py run_daily_sync`), >35% price-change anomaly flagging into `VerificationLog`, failure-safe record preservation, CSV/JSON import, user management, and system health monitoring.
- **Security & Privacy**: JWT authentication with token rotation/blacklisting, PBKDF2 password hashing, email verification & password reset flows, role-based access control, DPDP-aligned JSON data export, and account deletion.
- **Responsive PWA & Themes**: Zero-flicker Light, Dark, and System Default themes, mobile-first layout, and installable PWA manifest + service worker.

## Architecture

- **Backend (`backend/`)**:
  - `accounts`: Custom email `User`, `UserProfile`, `UserPreferences`, `EmailVerificationToken`, `PasswordResetToken`, `AuditLog`.
  - `telecom`: `Operator`, `TelecomCircle`, `TelecomPlan`, `PlanBenefit`, `PlanEligibility`, `PlanSubscription`, `SavedPlan`, `RecentlyViewedPlan`, `NetworkExperienceReport`.
  - `subscriptions`: `SubscriptionProvider`, `DigitalSubscription`, `SubscriptionTier`, `UserSubscription`.
  - `recommendations`: `Recommendation`, `RecommendationBreakdown`, `engine.py` (scoring, overlap detection, bundle optimiser).
  - `automation`: `DataSource`, `DataCollectionRun`, `PlanHistory`, `SubscriptionHistory`, `VerificationLog`, `adapters.py`, `pipeline.py`.
  - `notifications`: `Notification`, `NotificationPreference`, `UserFeedback`.
- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, React Router, Lucide Icons.

## Key API Endpoints

| Area | Endpoints |
| :--- | :--- |
| Health & Docs | `GET /api/health/`, `GET /api/docs/`, `GET /api/schema/` |
| Auth & Profile | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/logout/`, `POST /api/auth/verify-email/`, `POST /api/auth/forgot-password/`, `POST /api/auth/reset-password/`, `GET/PATCH /api/auth/me/`, `GET/PUT /api/auth/preferences/`, `POST /api/auth/onboarding/`, `GET /api/auth/export-data/`, `DELETE /api/auth/account/` |
| Telecom | `GET /api/telecom/operators/`, `GET /api/telecom/circles/`, `GET /api/telecom/plans/`, `POST /api/telecom/plans/compare/`, `POST /api/telecom/saved-plans/toggle/`, `GET /api/telecom/recently-viewed/`, `GET /api/telecom/network-summary/` |
| Subscriptions | `GET /api/subscriptions/catalog/`, `GET /api/subscriptions/tiers/`, `GET/POST/DELETE /api/subscriptions/inventory/` |
| Recommendations | `POST /api/recommendations/generate/`, `GET /api/recommendations/history/`, `POST /api/recommendations/optimise/` |
| Notifications & Feedback | `GET /api/notifications/alerts/`, `GET/PUT /api/notifications/preferences/`, `GET/POST /api/notifications/feedback/` |
| Admin & Automation | `GET/POST /api/automation/sources/`, `POST /api/automation/sources/<id>/run/`, `POST /api/automation/import/`, `GET/POST /api/automation/verifications/`, `GET /api/automation/monitoring/`, `GET/PATCH /api/auth/admin/users/` |

## Local Development

### 1. Backend
```powershell
cd backend
python -m venv .venv
# On Windows, clear PYTHONPATH if another Python version is in your global env:
$env:PYTHONPATH=""
.venv\bin\python.exe manage.py migrate
.venv\bin\python.exe manage.py seed_rechargewise
.venv\bin\python.exe manage.py runserver 127.0.0.1:8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173/`. API docs are at `http://127.0.0.1:8000/api/docs/`.

### Demonstration Accounts (Local Seeding Only)
- **Demo User**: `demo@rechargewise.local` / `RechargeWise!Demo2026`
- **Demo Admin**: `admin@rechargewise.local` / `RechargeWise!Admin2026`

*(Override `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` in `.env` before deploying.)*

## Running Tests

### Backend (`pytest`)
```powershell
$env:PYTHONPATH=""; backend\.venv\bin\python.exe -m pytest backend\tests -v
```

### Frontend Type-Check & Build
```powershell
cd frontend; npm run build
```

## Production Deployment

1. Copy `.env.example` to `.env` and set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `POSTGRES_PASSWORD`, `CORS_ALLOWED_ORIGINS`, and SMTP settings.
2. Start the full stack (PostgreSQL, Redis, Django/Gunicorn, Celery Worker, Celery Beat, Nginx/Frontend):
   ```bash
   docker compose up -d --build
   docker compose exec backend python manage.py migrate
   docker compose exec backend python manage.py seed_rechargewise
   ```
3. **External Data Feeds**: Configure `JIO_FEED_URL`, `AIRTEL_FEED_URL`, `VI_FEED_URL`, `BSNL_FEED_URL`, `TRAI_API_ENDPOINT`, etc. in `.env` when authorised partner feeds are available, or use the Admin CSV/JSON Import workflow. Unconfigured external sources safely report `requires_config` without overwriting verified records.
