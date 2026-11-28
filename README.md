# Airvana — Urban Air Quality Assistant

Airvana turns local outdoor air quality plus a family's saved rooms, routines, appliances, and maintenance history into a clear daily plan. The submitted link opens publicly; no sign-in is required to see the product.

## Public submission links

- `/` — public landing page with a **Test product** button that opens the seeded demo account
- `/preview` — public read-only sample plan with no login wall

Use the deployed root URL as the submission link, for example `<DEPLOYED_URL>/`. Replace `<DEPLOYED_URL>` with the real deployment URL before submitting. Do not submit `/dashboard`, `/plan`, `/household`, `/maintenance`, or `/masks` as the entry link; those are protected account features.

## How it works

1. A household saves location, members, rooms, appliances, and maintenance intervals.
2. Airvana stores an outdoor AQI snapshot and keeps older readings visible with a stale-data notice.
3. Deterministic code calculates AQI categories, due dates, intervals, and household-specific grounding.
4. Gemini, when configured, only proposes wording; validation ties numbers, rooms, devices, dates, and intervals back to saved data. If Gemini is unavailable, built-in presets keep the plan useful.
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

Demo account:

Use the **Test product** button on `/`. The credentials are intentionally kept in `frontend/src/lib/demoAccount.ts` as public demo data so the landing page can sign in without a login wall.

Press `q` + Enter or Ctrl+C to stop both services.

## Environment

Backend settings live in `backend/.env`:

- `DATABASE_URL` defaults to local SQLite; use hosted Postgres/LibSQL in production.
- `JWT_SECRET_KEY` must be replaced with a long random value in production.
- `GEMINI_API_KEY` is optional; the app falls back to presets.
- `GOOGLE_CLIENT_ID` is optional; the Google button only renders when configured.
- `ALLOWED_ORIGINS` must include the deployed frontend origin.

Frontend settings live in `frontend/.env.local`:

- `NEXT_PUBLIC_API_URL` points to the backend. Do not leave `http://localhost:8000` in a production deployment.
- `BACKEND_API_URL` overrides the server-side backend URL and should be set to the deployed backend HTTPS URL.
- `NEXT_PUBLIC_GOOGLE_CLIENT_ID` must match the backend Google client ID.

The browser calls same-origin `/api/*` routes; those routes forward to `BACKEND_API_URL`. If the backend URL is missing or still local in production, login returns a clear configuration error instead of a silent network failure.

## Verification

```powershell
cd backend
& ".venv\Scripts\python.exe" -m pytest -q
```

```bash
cd frontend
npm run typecheck
npm run build
```

## Authentication

Public routes are `/`, `/preview`, `/login`, and `/signup`. The submission entry is `/`; clicking **Test product** there signs into the seeded demo account and opens `/dashboard`. Account routes use cookie-only auth through the same-origin `/api/[...path]` proxy and are protected by middleware plus `ProtectedRoute`.
