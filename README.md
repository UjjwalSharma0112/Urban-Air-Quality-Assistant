# Airvana — Urban Air Quality Assistant

Airvana turns outdoor air quality into a practical daily plan for a household. Instead of showing an AQI number alone, it connects the reading with the rooms, routines, appliances, and maintenance tasks a family already has.

## Why this exists

Most air-quality tools stop at “the air is bad”. That leaves people guessing what to do indoors: open a window or keep it shut, wear a mask or skip it, run a purifier, clean a filter, or move plants. Airvana closes that gap by turning the reading into specific actions for the home.

## How it works

1. A household saves its location, members, rooms, appliances, and maintenance schedule.
2. Airvana keeps an outdoor AQI snapshot and marks older readings as stale.
3. It combines the reading with saved household details to suggest mask use, ventilation timing, indoor-air actions, and due tasks.
4. When Gemini is configured, it helps phrase the guidance. Every number, room, device, and date still comes from saved data; otherwise the app uses built-in wording.
5. The dashboard shows the plan with short explanations so a family can act without interpreting raw sensor data.

## What you can explore

- `/` — landing page with **Test product** to open the seeded demo household.
- `/dashboard` — daily plan, AQI summary, and due actions.
- `/household` — rooms, members, appliances, and location.
- `/wellness` — maintenance reminders and indoor comfort guidance.
- `/masks` — mask guidance by AQI category and activity.

Live app: https://air-quality-assistant-pi.vercel.app/

## Run locally

```bash
bash run.sh
```

Open `http://localhost:3000`. The local app seeds a sample household automatically.

## Checks

```bash
cd backend && .venv/Scripts/python.exe -m pytest -q
cd frontend && npm run typecheck && npm run build
```
