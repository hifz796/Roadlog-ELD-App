# RoadLog ELD — Setup Guide

A step-by-step walkthrough for getting the app running locally and then
deployed to Render. Follow this top to bottom the first time; after that,
use it as a reference.

---

## 0. What you need before you start

| Tool | Why | Check you have it |
|---|---|---|
| Docker Desktop (or Docker Engine + Compose) | Easiest way to run everything locally | `docker --version` |
| Git | To manage the code | `git --version` |
| A code editor (VS Code, etc.) | To look at / edit files | — |
| A Render account (free) | For deployment | https://render.com |
| A GitHub account | Render deploys from a Git repo | — |

If you'd rather run things natively instead of Docker, you'll also need:
- Python 3.12 (`python3 --version`)
- Node.js 20+ (`node --version`)
- PostgreSQL 16 (or just use SQLite for local testing — see below)

---

## 1. Unzip and open the project

```bash
unzip roadlog-eld-app.zip
cd eld-app
```

You should see this top-level layout:

```
eld-app/
  backend/       Django API
  frontend/      React app
  docker-compose.yml
  render.yaml
  README.md
```

---

## 2. Push it to GitHub (needed for Render later)

Render deploys from a Git repository, so do this now even if you're only
testing locally today.

```bash
git init
git add .
git commit -m "Initial commit: RoadLog ELD"
```

Create a new empty repo on GitHub (no README/license — you already have
files), then:

```bash
git remote add origin https://github.com/<your-username>/roadlog-eld.git
git branch -M main
git push -u origin main
```

---

## 3. Run it locally

### Option A — Docker Compose (recommended, fewer moving parts)

**Step 1.** Create your backend environment file:
```bash
cp backend/.env.example backend/.env
```
Open `backend/.env` and change `DJANGO_SECRET_KEY` to any random string
(it's fine to leave everything else as-is for local dev).

**Step 2.** Start everything:
```bash
docker compose up --build
```
This builds and starts Postgres, Redis, the Django backend, a Celery
worker, and the React dev server. First run takes a few minutes.

**Step 3.** Wait for these lines to confirm it's healthy:
```
backend_1   | Watching for file changes with StatReloader
frontend_1  | ➜  Local:   http://localhost:5173/
```

**Step 4.** In a second terminal, create your first admin account:
```bash
docker compose exec backend python manage.py create_admin \
  --username admin \
  --email admin@example.com \
  --password "ChangeMe123!" \
  --first-name Dispatch \
  --last-name Admin
```

**Step 5.** Open the app:
- Frontend: http://localhost:5173
- Backend API root: http://localhost:8000/api/
- Django admin (optional, for poking at the DB directly): http://localhost:8000/admin/

**To stop it:** `Ctrl+C`, then `docker compose down` (add `-v` to also wipe the database volume).

---

### Option B — Run natively (no Docker)

**Backend:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Postgres driver (psycopg2) is a separate optional file — only needed if
# you're NOT using USE_SQLITE=True below: pip install -r requirements-postgres.txt
cp .env.example .env
```

Now open `.env` and add one line to skip installing Postgres for now:
```
USE_SQLITE=True
```

Then:
```bash
python manage.py migrate
python manage.py create_admin --username admin --email admin@example.com --password "ChangeMe123!"
python manage.py runserver
```
Backend is now running at http://localhost:8000.

**Frontend** (open a new terminal):
```bash
cd frontend
npm install
npm run dev
```
Frontend is now running at http://localhost:5173 and proxies API calls to
your backend automatically (see `vite.config.ts`).

> Switch to real Postgres later by removing `USE_SQLITE=True` and filling
> in `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` in `.env`.

---

## 4. Try it out — a quick checklist

1. Go to http://localhost:5173 → you're redirected to **Sign in**.
2. Click **Create an account**, sign up as a driver.
3. You land on the dashboard. Fill in the trip form, e.g.:
   - Current location: `Richmond, VA`
   - Pickup location: `Baltimore, MD`
   - Drop-off location: `Newark, NJ`
   - Current cycle used (hrs): `10`
4. Click **Generate route & logs**. Within a few seconds you should see:
   - A status badge turn green (`scheduled`)
   - A route drawn on the map with pickup/drop-off markers
   - A **View log sheets** button showing a count (1 or more)
5. Click **View log sheets** → you should see a rendered Driver's Daily
   Log page matching the FMCSA grid layout, with Next/Prev if the trip
   spans multiple days.
6. Log out, then log back in as your admin account (`admin` /
   `ChangeMe123!`). Go to **Admin panel** (top nav) → select the driver you
   just signed up as → you should see their trip and be able to view the
   same log sheets.
7. Try the ⚙️ **Settings** menu → toggle **High contrast mode** and
   confirm the theme switches to a black/white/gold high-contrast look.

If all seven steps work, your setup is good.

---

## 5. Deploying to Render

### 5a. One-click Blueprint deploy (recommended)

1. Log into https://dashboard.render.com
2. Click **New +** → **Blueprint**
3. Connect your GitHub account if you haven't, then select the
   `roadlog-eld` repo you pushed in Step 2
4. Render reads `render.yaml` and shows you a preview of 4 resources:
   `eld-postgres`, `eld-redis`, `eld-backend`, `eld-frontend`
5. Click **Apply** — Render provisions everything and starts the first
   deploy. This takes several minutes (Postgres + Docker build).

### 5b. Wire up the two services to talk to each other

Once both services show **Live**:

1. Copy your frontend's URL, e.g. `https://eld-frontend.onrender.com`
2. Copy your backend's URL, e.g. `https://eld-backend.onrender.com`
3. Go to **eld-backend → Environment** and set:
   | Key | Value |
   |---|---|
   | `CORS_ALLOWED_ORIGINS` | `https://eld-frontend.onrender.com` |
   | `CSRF_TRUSTED_ORIGINS` | `https://eld-backend.onrender.com` |
4. Go to **eld-frontend → Environment** and set:
   | Key | Value |
   |---|---|
   | `VITE_API_BASE_URL` | `https://eld-backend.onrender.com/api` |
5. Click **Manual Deploy → Deploy latest commit** on both services so the
   new env vars take effect (env var changes alone don't rebuild a static
   site's JS bundle — it needs a fresh build since `VITE_API_BASE_URL` is
   baked in at build time).

### 5c. Create your first admin account on Render

1. Open **eld-backend** in the Render dashboard
2. Go to the **Shell** tab
3. Run:
   ```bash
   python manage.py create_admin \
     --username admin --email admin@example.com \
     --password "ChangeMe123!" --first-name Dispatch --last-name Admin
   ```

### 5d. Verify

Visit your frontend URL, sign up as a driver, generate a trip, and confirm
the map + log sheets render — then log in as admin and confirm you can see
that driver's trip. Same checklist as Section 4.

> **Free tier note:** Render's free web services spin down after 15
> minutes of inactivity and take ~30–60 seconds to wake back up on the
> next request — that's normal, not a bug.

### 5e. Deploying without the Blueprint (manual path)

If you'd rather click through resources one at a time instead of using
`render.yaml`:

1. **New + → PostgreSQL** — name it, note the Internal Database URL.
2. **New + → Redis** — name it, note the Internal Redis URL.
3. **New + → Web Service** — connect your repo, set:
   - Root directory: `backend`
   - Runtime: Docker (it will find `backend/Dockerfile`)
   - Add env vars: `DJANGO_SECRET_KEY` (click "Generate"), `DEBUG=False`,
     `ALLOWED_HOSTS=.onrender.com`, `DATABASE_URL` (paste from step 1),
     `REDIS_URL` (paste from step 2), plus the CORS/CSRF vars from 5b
     once you know the frontend URL.
   - After first deploy, open the Shell tab and run
     `python manage.py migrate`.
4. **New + → Static Site** — connect your repo, set:
   - Root directory: `frontend`
   - Build command: `npm install && npm run build`
   - Publish directory: `dist`
   - Env var: `VITE_API_BASE_URL=https://<your-backend>.onrender.com/api`
   - Add a redirect/rewrite rule: source `/*` → destination `/index.html`
     (needed so client-side routes like `/admin` don't 404 on refresh)

---

## 6. Environment variable reference

### Backend (`backend/.env`)
| Variable | Local default | Notes |
|---|---|---|
| `DJANGO_SECRET_KEY` | — | Set to any random string locally; Render generates one for you |
| `DEBUG` | `True` | Set `False` in production |
| `ALLOWED_HOSTS` | `*` | Set to `.onrender.com` (or your domain) in production |
| `USE_SQLITE` | `False` | Set `True` to skip installing Postgres locally |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | see `.env.example` | Ignored if `DATABASE_URL` is set |
| `DATABASE_URL` | unset | Auto-provided by Render when you attach a Postgres DB |
| `REDIS_URL` | `redis://localhost:6379/0` | Used by Celery |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated list of allowed frontend origins |
| `CSRF_TRUSTED_ORIGINS` | unset | Comma-separated list; needed in production |
| `OSRM_BASE_URL` | `https://router.project-osrm.org` | Free public routing API |
| `NOMINATIM_BASE_URL` | `https://nominatim.openstreetmap.org` | Free public geocoding API |

### Frontend (`frontend/.env`)
| Variable | Local default | Notes |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | Local dev uses the Vite proxy; set to your full backend URL + `/api` in production |

---

## 7. Troubleshooting

**"Could not find a location matching '...'"**
The geocoder (Nominatim) couldn't resolve the address. Try a more specific
value — `"Baltimore, MD"` works better than `"downtown"`.

**Trip status stays `pending` / fails immediately**
Check the backend logs (`docker compose logs backend` or the Render Logs
tab). The most common cause locally is no internet access to
`nominatim.openstreetmap.org` / `router.project-osrm.org` — both are
external free services, so the container/machine needs outbound internet.

**Frontend loads but every API call 401s / redirects to login**
Usually a CORS/CSRF mismatch in production. Double-check
`CORS_ALLOWED_ORIGINS` on the backend exactly matches your frontend's URL
(including `https://`, no trailing slash), and that you redeployed the
frontend after setting `VITE_API_BASE_URL` (it's baked into the JS bundle
at build time, not read at runtime).

**"relation does not exist" errors on Render**
Migrations haven't run. Open the backend's Shell tab and run
`python manage.py migrate` manually.

**Admin panel is empty / "Select a driver" never populates**
You need at least one driver account that has signed up and the user
viewing it must actually have `role=admin` — accounts created via the
public signup form are always `role=driver` by design; only
`create_admin` produces an admin account.

**High contrast toggle doesn't visually change much**
It's stored in `localStorage` under `hc_theme` and toggles the `hc` class
on `<html>`. If it's not applying, hard-refresh (the CSS is loaded once at
build time, not injected dynamically).

---

## 8. Where to go next

- `README.md` — architecture overview and API endpoint reference
- `backend/apps/hos_engine/rules.py` — every HOS limit, each traced back
  to its 49 CFR §395 citation
- `backend/apps/hos_engine/tests/test_scheduler.py` — run
  `USE_SQLITE=True python manage.py test` any time you change the
  scheduling logic, to make sure it's still compliant
