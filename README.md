# RoadLog ELD — Trip &amp; Hours-of-Service Log Generator

A full-stack app for property-carrying CMV drivers: enter a trip (current
location, pickup, drop-off, current 70-hr/8-day cycle used), and it returns
a driving route on a map plus fully HOS-compliant Driver's Daily Log sheets
— generated automatically from the FMCSA Hours-of-Service rules in
49 CFR §395.

**Stack:** Django 5 + DRF (modular monolith) · React 18 + Vite + TypeScript
+ Tailwind · PostgreSQL · Redis/Celery · Leaflet + OpenStreetMap · free
OSRM routing + Nominatim geocoding (no API keys required).

---

## 1. Architecture

```
backend/
  config/                 settings, urls, celery app
  apps/
    accounts/             User (driver/admin), DriverProfile, JWT auth
    trips/                Trip model, geocoding + OSRM routing services,
                           orchestration view (_build_trip)
    hos_engine/            <-- the compliance core, framework-agnostic
      rules.py             every HOS limit, traced to §395 citations
      scheduler.py         event-driven simulation; NEVER emits an
                           illegal schedule (breaks/resets inserted inline)
      day_split.py         slices the continuous schedule into calendar-day
                           Driver's Daily Log records
      validators.py        stage-1 input validation (types/units/ranges)
    logs/                  DailyLog model + SVG grid renderer that
                           replicates the FMCSA paper log layout
    core/                  standardized error handling +
                           InputValidationMiddleware (stage-1 request gate)

frontend/
  src/
    app/                  routing, NavBar
    context/               AuthContext, SettingsContext (high contrast)
    features/
      auth/                Login, Signup
      trip/                TripForm (editable top bar), DriverDashboard
      map/                 RouteMap (Leaflet)
      logsheet/             LogSheetViewer (paginated, downloadable)
      admin/                AdminDashboard (all drivers -> trips -> logs)
    components/ui/         Button (round, zoom-on-click), Card, Input, Toggle
    theme/                 Tailwind theme + high-contrast CSS overrides
```

### Two-stage HOS validation pipeline
1. **`InputValidationMiddleware`** (`apps/core/middleware/input_validation.py`)
   — runs before any view/serializer code touches the request; rejects
   malformed types, missing fields, and out-of-range values (e.g. cycle
   hours outside 0–70).
2. **`hos_engine.rules.validate_segment_sequence`** — an independent,
   from-scratch re-check of every generated duty segment against the 11-hr,
   14-hr, 30-min-break, 70-hr/8-day, and 34-hr-restart rules. The scheduler
   is built to never violate these in the first place, but nothing reaches
   the API response without passing this safety net too.

### Assumptions (per spec)
- Property-carrying driver, 70-hr/8-day cycle, no adverse driving
  conditions exception applied.
- 1 hour on-duty (not driving) for pickup, 1 hour for drop-off.
- Fuel stop (30 min, on-duty not driving) at least once every 1,000 miles.
- Rest periods use plain Off-Duty status (always sufficient to satisfy the
  same limits as the sleeper-berth split-rest provision, and keeps the
  generated log unambiguous).

---

## 2. Local development

### Option A — Docker Compose (recommended)
```bash
cp backend/.env.example backend/.env
docker compose up --build
```
- Backend: http://localhost:8000
- Frontend: http://localhost:5173
- Create your first admin account (in a second terminal):
  ```bash
  docker compose exec backend python manage.py create_admin \
    --username admin --email admin@example.com --password "ChangeMe123!" \
    --first-name Dispatch --last-name Admin
  ```

### Option B — Run natively
```bash
# Backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# only if you're connecting to real Postgres (skip this for SQLite):
#   pip install -r requirements-postgres.txt
cp .env.example .env
# quick start without installing Postgres: add USE_SQLITE=True to .env
python manage.py migrate
python manage.py create_admin --username admin --email admin@example.com --password "ChangeMe123!"
python manage.py runserver

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```
The Vite dev server proxies `/api` to `http://localhost:8000` (see
`vite.config.ts`) so you don't need to configure CORS for local dev.

### Running tests
```bash
cd backend
USE_SQLITE=True python manage.py test
```
Covers the HOS engine: single-day trips, multi-day trips requiring 10-hr
resets, 34-hr restarts triggered near the 70-hr cap, the 11-hr driving cap,
and that every calendar day sums to exactly 24 hours.

---

## 3. Deploying to Render

### Fastest path — Blueprint
This repo includes `render.yaml`. In the Render dashboard: **New +** →
**Blueprint** → point it at this repo. It provisions:
- `eld-postgres` (managed Postgres)
- `eld-redis`
- `eld-backend` (Docker web service running Django + gunicorn, migrations
  run automatically via `postDeployCommand`)
- `eld-frontend` (static site built from `frontend/`)

After the first deploy, set these two env vars on **eld-backend** (Render
will prompt for them since they're marked `sync: false`):
| Var | Value |
|---|---|
| `CORS_ALLOWED_ORIGINS` | `https://<your-eld-frontend>.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://<your-eld-backend>.onrender.com` |

And on **eld-frontend**:
| Var | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://<your-eld-backend>.onrender.com/api` |

Then redeploy both so the new env vars take effect.

### Provisioning the first admin on Render
Open a shell on the `eld-backend` service (Render dashboard → Shell tab):
```bash
python manage.py create_admin --username admin --email admin@example.com --password "ChangeMe123!"
```

### Manual path (without the Blueprint)
1. Create a **Postgres** instance on Render, copy its Internal Database URL.
2. Create a **Redis** instance, copy its Internal URL.
3. Create a **Web Service** from `backend/Dockerfile` (root dir `backend`).
   Set env vars: `DJANGO_SECRET_KEY` (generate one), `DEBUG=False`,
   `ALLOWED_HOSTS=.onrender.com`, `DATABASE_URL`, `REDIS_URL`,
   `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`.
   Run `python manage.py migrate` once via the Shell tab (or set it as a
   post-deploy command).
4. Create a **Static Site** with build command
   `cd frontend && npm install && npm run build` and publish directory
   `frontend/dist`. Set `VITE_API_BASE_URL` to your backend's `/api` URL.
   Add a rewrite rule `/* -> /index.html` (client-side routing).

---

## 4. API overview

| Endpoint | Method | Notes |
|---|---|---|
| `/api/auth/signup/` | POST | Driver self-signup only |
| `/api/auth/login/` | POST | Returns JWT access/refresh + user (role embedded) |
| `/api/auth/refresh/` | POST | Refresh access token |
| `/api/auth/me/` | GET | Current user |
| `/api/auth/admin/drivers/` | GET | Admin-only: list all drivers |
| `/api/trips/` | GET/POST | List own trips (admin: all trips) / create + auto-schedule a trip |
| `/api/trips/<id>/` | GET | Trip detail (route geometry, stops, status) |
| `/api/trips/admin/all/` | GET | Admin-only: every trip, every driver |
| `/api/trips/admin/driver/<id>/` | GET | Admin-only: one driver's trips |
| `/api/logs/trip/<trip_id>/` | GET | All daily log sheets (incl. rendered SVG) for a trip |
| `/api/logs/<id>/` | GET | One daily log sheet |

All error responses share one shape:
```json
{ "error": { "code": "...", "message": "...", "field": "..." } }
```

---

## 5. Notes on the free map/routing APIs

- **Geocoding:** OpenStreetMap Nominatim (`nominatim.openstreetmap.org`) —
  no key required, but please don't hammer it in production; consider
  self-hosting Nominatim or switching to a paid provider at scale.
- **Routing:** the public OSRM demo server
  (`router.project-osrm.org`) — same caveat; fine for demos/assessment,
  self-host OSRM for production traffic.
