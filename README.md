# Airvana — Urban Air Quality Assistant

Airvana turns local outdoor air quality plus a family's saved rooms, routines, appliances, and maintenance history into a clear daily plan. The submitted link opens publicly; no sign-in is required to see the product.

## Public submission links

- `/` — public landing page with a **Test product** button that opens a sample-data session automatically, no credentials required
- `/preview` — public read-only sample plan with no sign-in

- Live app: `https://air-quality-assistant-pi.vercel.app/`
- Demo video: `https://youtu.be/Hh05AJ8PkS4`
- Source: `https://github.com/UjjwalSharma0112/Urban-Air-Quality-Assistant`

Use the live app root as the submission link. Opening any account page without a login automatically starts the public sample-data session, so evaluators are not blocked by authentication.

## Problem statement coverage

- Household onboarding: My Home saves city, family members, rooms, appliances, and maintenance intervals once and reuses them daily.
- Outdoor air quality: the dashboard shows the cached AQI snapshot, weather, pollutant breakdown, AQI scale selection, and cleaner outdoor windows.
- Maintenance calendar: Wellness tracks due and overdue tasks, supports AI-assisted task creation, and lets the user mark work complete.
- Home air scan: Home Scan turns a room photo into structured observations with confidence flags; the photo is discarded and only reviewable details are saved.
- Plant care: the indoor plant guide answers plant questions, tracks saved plants by room and next review, suggests suitable plants, and can add a care check-in to Wellness.
- Daily intelligence: the personalized daily plan combines saved household context, current AQI, and maintenance status into practical actions.
- Mask guidance: the mask guide turns current outdoor conditions into a short recommendation.
- General AI help: Ask Airvana and Describe task provide grounded AI help without inventing rooms, devices, dates, or readings.
- Privacy and fallbacks: the public **Test product** account uses sample data only, and built-in wording is used when Gemini is unavailable.

## How it works

1. A household saves location, members, rooms, appliances, and maintenance intervals.
2. Airvana stores an outdoor AQI snapshot and keeps older readings visible with a stale-data notice. Opening the dashboard reads the cache; the Refresh button requests fresh data.
3. Airvana calculates AQI categories, due dates, and intervals from the saved household details.
4. When available, Gemini suggests wording; every number, room, device, and date is checked against saved data. Built-in wording is used when Gemini is unavailable.
5. The daily plan gives mask guidance, ventilation timing, indoor-air actions, and due maintenance with short explanations of impact.

## Run locally

From the repository root in Git Bash or another Bash shell:

```bash
bash run.sh
```

`run.sh` creates missing `.env` files, installs dependencies when needed, seeds the demo household, and starts:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`

Public demo access:

The **Test product** button on `/` opens a public sample-data session automatically. Any protected page also starts that session when opened without a login, so evaluators can review the full app without credentials.

Press `q` + Enter or Ctrl+C to stop both services.

## Environment

Backend settings live in `backend/.env`:

- `DATABASE_URL` defaults to local SQLite; use Neon Postgres for deployment.
- `JWT_SECRET_KEY` must be replaced with a long random value in production.
- `GEMINI_API_KEY` is optional; the app falls back to presets.
- `GOOGLE_CLIENT_ID` is optional; the Google button only renders when configured.
- `ALLOWED_ORIGINS` must include the deployed frontend origin.

Frontend settings live in `frontend/.env.local`:

- `NEXT_PUBLIC_API_URL` points to the backend. Do not leave `http://localhost:8000` in a production deployment.
- `BACKEND_API_URL` overrides the server-side backend URL and should be set to the deployed backend HTTPS URL.
- `NEXT_PUBLIC_GOOGLE_CLIENT_ID` must match the backend Google client ID.

The browser calls Airvana through the Next.js app, which forwards requests to `BACKEND_API_URL`. If the backend URL is missing or still local in production, login shows a general error; check `BACKEND_API_URL` in the deployment settings.

## Deploy on Vercel + Neon (free tier)

Create one Vercel project from `frontend/` and one from `backend/`. Vercel detects `backend/app/main.py`, and `backend/vercel.json` allows up to 60 seconds for each request.

Create a Neon free Postgres database and use its **pooled** connection string as the backend `DATABASE_URL`. Do not use SQLite on Vercel; temporary files do not persist. Neon pauses after inactivity on the free tier, so the first request after a pause can be slower.

Seed Neon once before deploying the backend:

```powershell
cd backend
py -m venv .venv
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt
$env:DATABASE_URL='<Neon pooled URL>'
& ".venv\Scripts\python.exe" -m app.seed
```

This creates the tables and demo account. On Vercel, the backend does not seed at startup. Run the seed command again only when you intentionally want to reset the public **Test product** account.

Backend Vercel environment variables:

- `DATABASE_URL` — Neon pooled Postgres URL; startup fails on Vercel if this is missing or still SQLite.
- `JWT_SECRET_KEY` — long random value; startup fails in production if the placeholder remains.
- `APP_ENV=production`.
- `GEMINI_API_KEY`, `GEMINI_MODEL` — optional; presets are used when Gemini is unavailable.
- `GOOGLE_CLIENT_ID` — optional; leave empty to hide Google sign-in.
- `ALLOWED_ORIGINS=https://<frontend>.vercel.app` — use your deployed frontend URL.
- `COOKIE_SECURE=true` — required over HTTPS.
- `COOKIE_NAME=bw_access_token` — keep the default cookie name used by the app.
- `COOKIE_SAMESITE=lax` — sufficient for the standard setup; use `none` only if the browser calls the backend directly.
- `BACKEND_API_URL` is not needed on the backend.

Frontend Vercel environment variables:

- `BACKEND_API_URL=https://<backend>.vercel.app`.
- `NEXT_PUBLIC_API_URL=https://<backend>.vercel.app`.
- `NEXT_PUBLIC_GOOGLE_CLIENT_ID` — optional and only when Google sign-in is configured.

`VERCEL=1` is provided by Vercel automatically. On Vercel, the backend does not run background refresh jobs; opening the dashboard reads the cached air-quality snapshot and the Refresh button requests fresh data. The database and demo account are created only by the manual seeding step above.

## Verification

```powershell
cd backend
& ".venv\Scripts\python.exe" -m pytest -q
```

```bash
cd frontend
npm test
npm run typecheck
npm run build
```

## Authentication

Public routes are `/`, `/preview`, `/login`, and `/signup`; `/` is the submission entry with the **Test product** button. Account routes use cookies, and opening one without a session automatically starts the public sample-data session before the page loads.
