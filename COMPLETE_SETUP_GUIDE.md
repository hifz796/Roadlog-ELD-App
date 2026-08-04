# RoadLog ELD — Complete Setup Guide

This is the full, start-to-finish guide: local setup, exactly how to fill
in every `.env` value, deploying to Render, and what a recruiter (or
anyone else) will actually see when they visit your deployed link.

---

## Part 1 — Get the code ready

```bash
unzip roadlog-eld-app.zip
cd eld-app
git init
git add .
git commit -m "Initial commit: RoadLog ELD"
```

Create an empty repo on GitHub (don't add a README there — you already
have one), then:

```bash
git remote add origin https://github.com/<your-username>/roadlog-eld.git
git branch -M main
git push -u origin main
```

You need this on GitHub before Render can deploy it.

---

## Part 2 — Filling in `backend/.env` (local development)

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env`. Here is **exactly** what to put in every field and why:

```bash
# ── Secret key ──────────────────────────────────────────────────────────
DJANGO_SECRET_KEY=change-me-to-a-random-secret
```
This signs session cookies and JWT-adjacent internals. For local dev, any
random string works. Generate a real one with:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```
Paste the output in place of `change-me-to-a-random-secret`.
**Never reuse this value in production — Render generates its own.**

```bash
DEBUG=True
```
Keep `True` locally (gives you readable error pages). You'll set this to
`False` on Render.

```bash
ALLOWED_HOSTS=*
```
`*` is fine for local dev only. In production this must be a real
allow-list (Render's blueprint sets it to `.onrender.com` for you).

```bash
USE_SQLITE=False
```
Change this to `USE_SQLITE=True` **only if** you don't want to install
Postgres locally. If `True`, everything below in the DB section is
ignored — Django uses a `db.sqlite3` file instead. If you're using Docker
Compose, leave it `False` (Compose starts a real Postgres for you).

```bash
DB_NAME=eld_db
DB_USER=eld_user
DB_PASSWORD=eld_pass
DB_HOST=localhost
DB_PORT=5432
```
These four only matter if `USE_SQLITE=False` **and** you're not using
Docker Compose (i.e. you installed Postgres yourself). If you installed
Postgres locally, replace these with the database name/user/password/host
you created. If you're using Docker Compose, don't touch these —
`docker-compose.yml` overrides `DB_HOST` to `postgres` automatically.

```bash
# DATABASE_URL=postgres://user:pass@host:5432/dbname
```
Leave this commented out / blank locally. Render sets this automatically
when you attach a managed Postgres database — when it's present, it takes
priority over all four `DB_*` fields above.

```bash
REDIS_URL=redis://localhost:6379/0
```
Only needed if you're running Celery locally outside Docker. With Docker
Compose this is already handled. Redis powers background task processing
(not required for the core trip/log feature to work, since scheduling
runs synchronously in the request — this is here for future async work).

```bash
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```
This must **exactly** match the URL(s) your frontend runs on, comma
separated, no trailing slash. Locally, the Vite dev server is
`http://localhost:5173`, so the default is correct as-is — don't change
it for local dev.

```bash
CSRF_TRUSTED_ORIGINS=http://localhost:5173
```
Same idea, only relevant once `DEBUG=False`. Leave as default locally.

```bash
OSRM_BASE_URL=https://router.project-osrm.org
NOMINATIM_BASE_URL=https://nominatim.openstreetmap.org
```
Free public routing/geocoding APIs — **don't change these** unless you're
self-hosting your own OSRM/Nominatim instance later.

### `frontend/.env`

```bash
cp frontend/.env.example frontend/.env
```
```bash
VITE_API_BASE_URL=/api
```
Leave this exactly as `/api` for local dev — Vite's dev server proxies
`/api/*` requests to your backend automatically (configured in
`vite.config.ts`). You only change this value when deploying (see Part 4).

---

## Part 3 — Run it locally

### Docker Compose (recommended)
```bash
docker compose up --build
```
Then, in a second terminal, create your admin login:
```bash
docker compose exec backend python manage.py create_admin \
  --username admin --email admin@example.com --password "ChangeMe123!" \
  --first-name Dispatch --last-name Admin
```
Open http://localhost:5173.

### Native (no Docker)
```bash
# Terminal 1 — backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# psycopg2 (Postgres driver) is a separate optional install — it can fail
# to build on Windows without a local Postgres/pg_config. Skip it if
# you're using USE_SQLITE=True; otherwise: pip install -r requirements-postgres.txt
# make sure USE_SQLITE=True is set in backend/.env if you skipped Postgres
python manage.py migrate
python manage.py create_admin --username admin --email admin@example.com --password "ChangeMe123!"
python manage.py runserver

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

### Smoke-test checklist
1. Sign up as a driver at `/signup`
2. Submit a trip (e.g. Richmond, VA → Baltimore, MD → Newark, NJ, cycle used `10`)
3. Confirm the map draws a route and the status badge turns green
4. Click **View log sheets** — confirm the FMCSA-style grid renders
5. Log out, log in as `admin` — go to **Admin panel** — select the driver — view the same logs
6. Toggle **High contrast mode** in Settings and confirm the theme changes

If all six pass, you're ready to deploy.

---

## Part 4 — Deploying to Render

### 4a. Blueprint deploy
1. https://dashboard.render.com → **New +** → **Blueprint**
2. Select your `roadlog-eld` GitHub repo
3. Render reads `render.yaml` and provisions 4 resources:
   `eld-postgres`, `eld-redis`, `eld-backend`, `eld-frontend`
4. Click **Apply** and wait (first deploy takes several minutes)

### 4b. Filling in the Render env vars

Render's blueprint auto-generates and auto-wires most values
(`DJANGO_SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`). You manually fill in
**three** values, in this order, because each depends on a URL Render only
assigns after the first deploy:

**Step 1.** Wait for both `eld-backend` and `eld-frontend` to show
**Live**, then copy their URLs from the dashboard, e.g.:
- Backend: `https://eld-backend-xxxx.onrender.com`
- Frontend: `https://eld-frontend-xxxx.onrender.com`

**Step 2.** Go to **eld-backend → Environment** and add/edit:

| Key | Value | Example |
|---|---|---|
| `CORS_ALLOWED_ORIGINS` | your frontend URL, no trailing slash | `https://eld-frontend-xxxx.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | your backend URL, no trailing slash | `https://eld-backend-xxxx.onrender.com` |

**Step 3.** Go to **eld-frontend → Environment** and add/edit:

| Key | Value | Example |
|---|---|---|
| `VITE_API_BASE_URL` | your backend URL + `/api` | `https://eld-backend-xxxx.onrender.com/api` |

**Step 4.** Redeploy both services (**Manual Deploy → Deploy latest
commit**) so the changes take effect. This step is required for the
frontend specifically — `VITE_API_BASE_URL` gets compiled into the JS
bundle at build time, so just changing the env var without rebuilding does
nothing.

### 4c. Create your admin account on Render
Open **eld-backend → Shell** tab and run:
```bash
python manage.py create_admin \
  --username admin --email admin@example.com \
  --password "ChangeMe123!" --first-name Dispatch --last-name Admin
```

### 4d. Verify
Visit your frontend URL and run through the same 6-step checklist from
Part 3.

---

## Part 5 — Will a recruiter see the full, working website?

**Yes — with a few practical caveats worth knowing before you send the link.**

**What they'll see:** a real, public HTTPS URL
(`https://eld-frontend-xxxx.onrender.com`) that works exactly like your
local version — they can sign up, submit a trip, see the map and log
sheets, and (if you give them admin credentials) view the admin panel.
Nothing is hidden behind a login wall except the app's own driver/admin
accounts, which is expected behavior, not a limitation.

**Things that will affect their first impression, on Render's free tier:**

1. **Cold starts.** Free web services spin down after ~15 minutes of no
   traffic and take 30–60 seconds to wake up on the next request. If a
   recruiter clicks your link cold, the page (or the first API call) may
   hang or spinner for a bit before responding. This is the single
   biggest thing to plan around — see mitigation below.

2. **Free Postgres expires.** Render's free Postgres databases are
   deleted after 30 days of the *plan*, not activity — check the current
   terms on your dashboard before an interview, since a deleted DB means
   an empty app. If it's been a while, log in and confirm your data's
   still there, or reseed a demo trip.

3. **No custom domain by default.** You get a
   `*.onrender.com` URL, which is fine and normal for a portfolio project
   — just make sure the frontend and backend subdomains you send match
   what's actually live (double-check for typos when you paste the link).

4. **They start on a login screen**, not a live demo. Most recruiters
   won't want to create an account just to poke around.

**Recommended mitigations, all quick:**
- **Seed a demo driver account** (`demo` / a password you're comfortable
  sharing) with a couple of pre-generated trips, so a recruiter can log in
  and immediately see populated data instead of an empty dashboard.
- **Visit the link yourself 2–3 minutes before sending it** so the free
  service is "warm" when they click.
- **Mention the cold-start behavior up front** if you're sending this in
  an email — one line like *"first load may take ~30s to wake the free
  server"* turns a potential red flag into a demonstration that you
  understand your own deployment.
- If this is for a real interview and you want zero cold-start risk,
  Render's paid **Starter** tier (few dollars/month) keeps the service
  always warm — worth it for the day of an interview if you can swing it.

**On data/privacy:** since this is a demo app, don't put real personal
information (real names, real license numbers, etc.) into any account you
create for demoing — use obviously fake placeholder data throughout.

---

## Part 6 — Quick reference: every env var, in one place

### Backend
| Variable | Local value | Production (Render) value |
|---|---|---|
| `DJANGO_SECRET_KEY` | any random string | auto-generated by Render |
| `DEBUG` | `True` | `False` |
| `ALLOWED_HOSTS` | `*` | `.onrender.com` |
| `USE_SQLITE` | `True` or `False` | not used (Render always uses `DATABASE_URL`) |
| `DB_NAME`/`DB_USER`/`DB_PASSWORD`/`DB_HOST`/`DB_PORT` | your local Postgres, or ignored if `USE_SQLITE=True` | not used |
| `DATABASE_URL` | unset | auto-filled from attached Postgres |
| `REDIS_URL` | `redis://localhost:6379/0` | auto-filled from attached Redis |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | your deployed frontend URL |
| `CSRF_TRUSTED_ORIGINS` | unset/localhost | your deployed backend URL |
| `OSRM_BASE_URL` | `https://router.project-osrm.org` | same |
| `NOMINATIM_BASE_URL` | `https://nominatim.openstreetmap.org` | same |

### Frontend
| Variable | Local value | Production (Render) value |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | `https://<your-backend>.onrender.com/api` |

---

## Part 7 — Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| "Could not find a location matching '...'" | Nominatim couldn't resolve the address | Use a more specific place name, e.g. `"Baltimore, MD"` not `"downtown"` |
| Trip stays `pending` / fails instantly | No outbound internet to OSRM/Nominatim | Check container/host has internet access |
| Every API call 401s after deploy | CORS/CSRF URL mismatch | Re-check `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` match exactly, redeploy |
| `relation does not exist` on Render | Migrations never ran | Shell tab → `python manage.py migrate` |
| Admin panel shows no drivers | Only `create_admin` produces `role=admin`; public signup always creates `role=driver` | That's expected — sign up a driver separately to populate the list |
| High contrast toggle looks unchanged | Stale cached build | Hard refresh the page |
