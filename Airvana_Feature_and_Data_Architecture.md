# Airvana — Feature List, Data Storage & Daily Intelligence Design

> Original challenge brief. The implemented app is described in `README.md`; photo room scans and the earlier polling design are not part of the current build.

## 1. Product concept

**Airvana** is a personal and family air-quality assistant. It combines:

1. A household profile saved during onboarding.
2. Live outdoor air-quality and weather data.
3. Structured room information extracted from photographs.
4. A maintenance calendar for appliances and cleaning.
5. Plant-care records and room sunlight conditions.
6. A recommendation engine that creates a practical daily plan.

The system should not ask the user to repeat information every day. It retrieves the saved household and room context, checks what has changed, and generates recommendations for that day.

---

## 2. Main feature list

### A. Household onboarding

Collect information once and allow the user to update it later.

- City or location (manual entry or optional location permission).
- Household size.
- Family members and age groups.
- Optional sensitivities or special considerations.
- Work, school, commute, exercise, and other daily schedules.
- Typical time spent outdoors.
- Budget for air-quality improvements.
- Language and notification preferences.

**Storage:** Save this information in a household profile. Keep optional health-related information minimal and user-controlled.

### B. Daily outdoor air-quality and weather check

Fetch when the user refreshes or opens the app. Do not rely on a paid scheduler or a continuously running AQI job.

- Current AQI and available pollutant concentrations (PM2.5, PM10, NO2, O3, etc.).
- AQI forecast or hourly trend, when available.
- Temperature, humidity, wind, and rain.
- Source and last-updated timestamp.
- Clear explanation of what the conditions mean.
- Outdoor activity suggestions and better time windows, where forecast data supports them.

For an India-focused product, select and label the Indian AQI methodology when using CPCB-compatible data. Do not mix Indian AQI values and US AQI categories as if they were the same scale.

### C. AI home scan

The user uploads photos of rooms such as the bedroom, living room, kitchen, or balcony.

The image is analysed, but the original image does not need to be retained.

The analysis can identify visible information such as:

- Likely room type.
- Visible windows, doors, and balcony access.
- Visible ventilation equipment or exhaust hood.
- Visible air purifier and its approximate placement.
- Carpets, rugs, curtains, and upholstered furniture.
- Visible potential indoor smoke sources, such as candles or incense.
- Visible plants and their approximate placement.
- Visible damp patches or possible mould-like areas (flag as uncertain, not a diagnosis).
- Approximate light conditions only when reasonably apparent.

The result is saved as structured room data. Each observation should record its confidence and whether it was confirmed by the user.

**Important limitations:** A photograph cannot measure PM2.5, prove airflow, determine whether an exhaust duct vents outdoors, establish actual sunlight duration, or reliably determine hidden mould. Ask the user to confirm uncertain details.

### D. Room and plant advisor

For plant recommendations, combine:

- Room-analysis results.
- User-confirmed window direction (north, south, east, or west).
- Approximate direct-sunlight hours.
- Shading from buildings, balconies, and curtains.
- Local climate and weather.
- Available space.
- Pets or other plant-safety considerations.
- User's preferred maintenance effort.

Recommend plants based on suitability and care requirements—not as a way to meaningfully filter indoor air. Houseplants should not be presented as a replacement for source control or a suitable air purifier.

For existing plants, track:

- Plant name/species, if known.
- Room and placement.
- Light preference.
- Watering guidance.
- Last watered date.
- Next watering review date.
- Seasonal care notes.
- Whether it should be moved away from direct sunlight or a cold/hot window.

Do not water plants solely because a fixed number of days has passed. Use species-specific guidance and account for season, temperature, humidity, pot size, soil conditions, and the user's observation of the soil. Present reminders as **check whether watering is needed**, not as an unconditional instruction.

### E. Home maintenance tracker

Track recurring cleaning and appliance maintenance.

| Item | Information to store | Daily system behaviour |
|---|---|---|
| Kitchen chimney/exhaust hood | Last cleaned date, recommended interval, next due date | Flag when due or overdue |
| Damp-cloth dusting | Last completed date, preferred frequency, rooms covered | Add to today's chores when due |
| Air purifier usage | Room, device, usage status or hours if available | Include usage guidance when relevant |
| Purifier filter | Filter type, installation date, model, manufacturer guidance, last replacement | Calculate review/replacement date from the device guidance |
| Purifier pre-filter | Last cleaned date and recommended interval | Remind user to inspect or clean when due |
| Curtains | Last washed date and preferred interval | Add a cleaning reminder when due |
| Carpets/rugs | Last vacuumed or cleaned date and method | Remind based on household preference |
| AC filters | Last cleaned date and manufacturer guidance | Remind when due |
| Exhaust fan | Last cleaned date and interval | Remind when due |
| Humidifier, if present | Last cleaned date and care instructions | Remind about cleaning and water replacement |

Users should be able to:

- Mark a task as completed.
- Edit the date and recurrence interval.
- View upcoming and overdue tasks.
- See maintenance history.
- Add a device or room.
- Optionally attach a photo as proof of completion.

**Do not assume every chimney needs cleaning every two weeks.** Store a default interval only as a configurable starting point, and let users follow the manufacturer's instructions and actual usage. The same principle applies to purifier filters: use the model's guidance and filter indicator where available. A photo cannot reliably tell how much filter life remains.

### F. Personalized daily plan

Generate a plan using:

- Household profile.
- Family members' schedules.
- Current and forecast outdoor AQI.
- Weather conditions.
- Room information.
- Maintenance tasks due.
- Plant-care checks due.
- User preferences and budget.

Example plan items:

- Consider moving outdoor exercise indoors during elevated particulate pollution.
- Check conditions again before a planned school commute or evening walk.
- Use the kitchen exhaust hood during cooking if it vents outdoors and the setup is appropriate; consider the outdoor-air and make-up-air trade-off.
- Complete damp-cloth dusting if it is due.
- Inspect the purifier pre-filter if its maintenance date is due.
- Check whether a particular plant needs water.
- Move a plant only if its species and actual light conditions indicate that the current placement is unsuitable.

Each recommendation should include **why it is suggested**, its priority, and whether it is based on live data, saved information, a user observation, or an estimate.

### G. Mask advisor

Use deterministic rules and reliable product/standard information rather than asking an LLM to invent a mask rating.

- Identify whether the main concern is particulate pollution or a different pollutant.
- Explain that well-fitting particulate respirators such as NIOSH-approved N95 or suitable FFP2 respirators can reduce inhaled particles when correctly fitted.
- Explain fit, seal checks, facial hair, and correct sizing.
- Do not imply that a mask makes every outdoor condition safe.
- Do not automatically map an AQI number to N95, N99, or N100. AQI is a communication index, not a respirator-selection standard.
- Do not recommend N100 simply because AQI crosses a particular threshold. Higher filtration ratings do not compensate for poor fit, and comfort and correct use matter.
- For gases and vapours, a particulate-only respirator may not provide the required protection.

The app should show the AQI system, pollutant, source, and timestamp behind any advice. For medical conditions or symptoms, direct users to appropriate professional guidance rather than diagnosing them.

### H. AI air-quality copilot

Allow questions such as:

- “Should I open my bedroom windows now?”
- “What should my family do today?”
- “Which room should I put the purifier in?”
- “What maintenance is due this week?”
- “Is this plant suitable for my balcony?”

The copilot receives only the relevant saved household and room context plus current data. It should not receive every record in the database unnecessarily.

---

## 3. How the data should be stored

Use **SQLite** for a small prototype. It is simple, free, and sufficient for a single-instance application. Use separate tables for entities that need independent updates and history. A JSON column is useful for flexible room-analysis observations and structured AI outputs.

Do not use the LLM conversation history as the database. The database is the source of truth.

### Suggested entities

#### `users`

| Field | Purpose |
|---|---|
| `id` | User identifier |
| `email` | Login identity, if authentication is implemented |
| `created_at` | Account creation time |

#### `households`

| Field | Purpose |
|---|---|
| `id` | Household identifier |
| `owner_user_id` | Owner |
| `location` | City or selected location |
| `latitude`, `longitude` | Optional coordinates, with consent |
| `preferences_json` | Budget, language, notification preferences |
| `created_at`, `updated_at` | Record timestamps |

#### `family_members`

| Field | Purpose |
|---|---|
| `id` | Member identifier |
| `household_id` | Household relationship |
| `display_name` | Optional name or label |
| `age_group` | Age band rather than full date of birth |
| `routine_json` | School, work, commute, exercise schedule |
| `considerations_json` | Optional user-provided considerations |

Keep sensitive information optional, minimal, access-controlled, and editable/deletable by the user.

#### `rooms`

| Field | Purpose |
|---|---|
| `id` | Room identifier |
| `household_id` | Household relationship |
| `name` | Bedroom, kitchen, living room, balcony, etc. |
| `room_type` | Structured room category |
| `confirmed_details_json` | Details explicitly confirmed by the user |
| `created_at`, `updated_at` | Record timestamps |

#### `room_analyses`

| Field | Purpose |
|---|---|
| `id` | Analysis identifier |
| `room_id` | Room relationship |
| `analysis_json` | Structured observations from image analysis |
| `model_name` | Model used, if applicable |
| `created_at` | Analysis timestamp |

Do not store the uploaded photo by default. Process it for analysis, discard the original after processing, and store the structured result. If image retention is ever added, make it an explicit opt-in with a clear retention and deletion policy.

#### `devices`

| Field | Purpose |
|---|---|
| `id` | Device identifier |
| `household_id` | Household relationship |
| `room_id` | Optional room relationship |
| `device_type` | Purifier, chimney, AC, exhaust fan, humidifier |
| `brand_model` | Optional model details |
| `manufacturer_guidance_json` | Filter or maintenance instructions |
| `created_at`, `updated_at` | Record timestamps |

#### `maintenance_tasks`

| Field | Purpose |
|---|---|
| `id` | Task identifier |
| `household_id` | Household relationship |
| `room_id` | Optional room relationship |
| `device_id` | Optional device relationship |
| `task_type` | Damp dusting, chimney cleaning, filter replacement, etc. |
| `last_completed_at` | Last completion date |
| `interval_days` | Configurable recurrence interval, if applicable |
| `next_due_at` | Calculated next due date |
| `notes` | User notes or manufacturer instructions |
| `is_active` | Whether the task is active |

Keep a separate `maintenance_history` table if users need a full audit trail of every completion, not just the latest date.

#### `plants`

| Field | Purpose |
|---|---|
| `id` | Plant identifier |
| `household_id` | Household relationship |
| `room_id` | Room where it is placed |
| `species` | Plant species/name, confirmed if possible |
| `care_profile_json` | Light, watering, and care guidance |
| `last_watered_at` | Last watering date |
| `next_check_at` | Next soil/moisture check reminder |
| `notes` | User observations |

#### `aqi_snapshots`

| Field | Purpose |
|---|---|
| `id` | Snapshot identifier |
| `household_id` | Household relationship |
| `aqi_value` | AQI value |
| `aqi_standard` | Indian AQI, US AQI, or other named standard |
| `pollutants_json` | Available pollutant readings |
| `weather_json` | Temperature, humidity, wind, etc. |
| `source` | Data provider |
| `observed_at` | Provider observation timestamp |
| `fetched_at` | Time your backend fetched it |
| `change_from_previous` | Optional computed difference from the previous valid snapshot |
| `is_material_change` | Whether configured change-detection rules were triggered |

#### `daily_plans`

| Field | Purpose |
|---|---|
| `id` | Plan identifier |
| `household_id` | Household relationship |
| `plan_date` | Date the plan applies to |
| `context_snapshot_json` | Relevant inputs used for the plan |
| `plan_json` | Structured recommendations |
| `created_at` | Generation timestamp |
| `trigger_reason` | Initial generation, material AQI change, maintenance change, profile change, etc. |
| `context_version` | Optional version/hash to avoid regenerating from unchanged context |

Store the inputs used for a plan so that the app can explain why a recommendation was made. Avoid saving unnecessary personal data in this snapshot.

---

## 4. Example room JSON

A room analysis should distinguish what the model sees from what the user confirms.

```json
{
  "room_type": {
    "value": "bedroom",
    "confidence": 0.96,
    "status": "observed"
  },
  "visible_features": [
    {
      "feature": "window",
      "value": true,
      "confidence": 0.98,
      "status": "observed"
    },
    {
      "feature": "curtains",
      "value": true,
      "confidence": 0.94,
      "status": "observed"
    },
    {
      "feature": "air_purifier",
      "value": false,
      "confidence": 0.82,
      "status": "observed"
    }
  ],
  "unknowns": [
    "window_direction",
    "daily_direct_sunlight_hours",
    "whether_the_window_opens",
    "actual_indoor_pm25"
  ],
  "user_confirmed": {
    "window_direction": "east",
    "direct_sunlight_hours": 2
  },
  "analysis_version": 1
}
```

The values above are an example of the data format, not a claim about a real room.

### Important data rule

Do not let a low-confidence AI observation overwrite a user-confirmed fact. Keep the source and confidence for each important observation.

---

## 5. Example daily workflow

A daily plan does not need to be generated entirely by an LLM from scratch.

### Step 1 — Retrieve household context

Load:

- Household location and preferences.
- Family members' routines.
- Room records and confirmed details.
- Registered devices.
- Plant records.

### Step 2 — Fetch current conditions

Fetch AQI and weather from the selected data provider. Save a timestamped snapshot and identify the AQI standard.

### Step 3 — Run deterministic checks

Run ordinary application code to calculate:

- Which maintenance tasks are due or overdue.
- Which plants need a watering/soil check.
- Whether a purifier filter has reached its manufacturer-specified review date.
- Which family members have outdoor activities.
- Whether current or forecast conditions warrant an outdoor-activity warning.
- Whether any user preferences or budget constraints apply.

These checks should be repeatable and testable without an AI model.

### Step 4 — Build a compact context object

Pass only relevant information to the planning stage.

Example:

```json
{
  "date": "2026-11-25",
  "location": {
    "city": "Example City"
  },
  "outdoor_conditions": {
    "aqi": 165,
    "aqi_standard": "example_standard",
    "main_pollutant": "PM2.5",
    "source": "configured_provider",
    "observed_at": "2026-11-25T08:00:00"
  },
  "household": {
    "members": [
      {
        "age_group": "adult",
        "outdoor_activity": "commute"
      },
      {
        "age_group": "child",
        "outdoor_activity": "school"
      }
    ]
  },
  "rooms": [
    {
      "name": "bedroom",
      "window_direction": "east",
      "purifier_present": true
    }
  ],
  "maintenance_due": [
    {
      "task": "damp_cloth_dusting",
      "room": "bedroom",
      "status": "due"
    }
  ],
  "plant_checks_due": [
    {
      "plant": "snake_plant",
      "room": "living_room",
      "action": "check_soil_before_watering"
    }
  ]
}
```

The numbers and records here are illustrative.

### Step 5 — Generate the plan

Use AI to turn the compact context into a readable, prioritized plan. Require structured output, for example:

```json
{
  "summary": "Outdoor particulate pollution is elevated today.",
  "recommendations": [
    {
      "category": "outdoor_activity",
      "priority": "high",
      "action": "Consider moving strenuous outdoor exercise indoors.",
      "reason": "The latest available particulate reading is elevated.",
      "source": "live_aqi"
    },
    {
      "category": "maintenance",
      "priority": "normal",
      "action": "Complete damp-cloth dusting in the bedroom.",
      "reason": "The saved maintenance schedule indicates this task is due.",
      "source": "maintenance_calendar"
    },
    {
      "category": "plant_care",
      "priority": "low",
      "action": "Check the soil before watering the snake plant.",
      "reason": "A plant-care check is due; watering depends on soil condition.",
      "source": "plant_schedule"
    }
  ]
}
```

Validate the AI response against a schema before displaying or saving it. The AI must not invent AQI readings, maintenance dates, device specifications, or plant species.

### Step 6 — Save and display

Save the generated plan with its date and context snapshot. Let users mark recommendations complete, dismiss them, or correct the underlying data.

---

## 6. What should use AI and what should use normal code?

| Feature | Recommended implementation | Why |
|---|---|---|
| Room photo interpretation | Multimodal AI | Visual interpretation is useful |
| Convert room analysis to JSON | AI with schema validation | Flexible image observations |
| Confirm uncertain room details | User input | The image cannot establish everything |
| AQI retrieval | API + backend code | Must use real provider data |
| AQI category and threshold checks | Deterministic code | Consistent and testable |
| Maintenance due-date calculation | Deterministic code | Date arithmetic does not need AI |
| Plant watering reminder | Rules + user observations | Species and actual conditions matter |
| Plant suitability for a room | AI-assisted recommendation + care database/rules | Combines room and plant context |
| Window timing suggestions | Rules using outdoor data, weather, and available indoor data | Avoid unsupported guesses |
| Mask guidance | Curated rules and trusted standards | Safety-sensitive; avoid invented ratings |
| Daily plan wording and prioritization | AI, constrained by retrieved facts | Personalizes the explanation |
| Budget-based suggestions | Rules/catalogue + optional AI explanation | Avoid invented prices or benefits |
| Maintenance / plant due checks | Two-minute backend polling loop plus checks on app/API activity | Timestamp comparisons do not require an LLM |
| AQI refresh | Fetch on app refresh/open, respecting provider limits | No background AQI scheduler needed |
| Plan updates after AQI change | Compare consecutive valid snapshots; update only on material changes | Avoids unnecessary AI calls |

**Core principle:** AI interprets and explains. Application code retrieves facts, calculates dates, enforces constraints, and validates outputs.

---

## 7. Maintenance recurrence logic

For a recurring task:

```text
next_due_date = last_completed_date + configured_interval
```

Then:

```text
if today > next_due_date:
    status = "overdue"
elif today == next_due_date:
    status = "due"
else:
    status = "upcoming"
```

For manufacturer-controlled tasks, use the manufacturer's stated interval or device indicator where available. Let the user override the interval.

For tasks whose timing depends on use or visible condition, prefer an inspection reminder rather than an unconditional cleaning instruction.

Examples:

- **Chimney:** track last cleaning and usage; use manufacturer guidance and actual grease build-up.
- **Damp dusting:** user-configurable household routine.
- **Purifier filter:** record filter installation date and model; follow manufacturer guidance and filter indicator.
- **Plant:** remind the user to check soil; do not automatically instruct watering on a fixed schedule.

---

## 8. Suggested backend architecture

A cost-conscious first version can use:

- **Frontend:** Next.js + TypeScript.
- **Backend:** FastAPI.
- **Database:** SQLite for the prototype.
- **AI:** Gemini or another available multimodal/text model, used selectively.
- **AQI and weather:** external providers with clear source attribution and timestamps.
- **Polling:** a lightweight backend loop that checks timestamp-based maintenance and plant-care tasks every 2 minutes while the backend process is alive. Also run the same checks when a user opens the app or makes an API request, so checks are not missed if free hosting sleeps.
- **Hosting:** free tiers where suitable, while checking current limits and persistence behaviour. Do not assume a free host keeps the backend alive continuously.

Suggested backend modules:

```text
app/
  api/
    onboarding.py
    rooms.py
    aqi.py
    plans.py
    maintenance.py
    plants.py
  services/
    image_analysis.py
    aqi_provider.py
    weather_provider.py
    maintenance_engine.py
    plant_care_engine.py
    recommendation_engine.py
    daily_plan_generator.py
  models/
    user.py
    household.py
    room.py
    device.py
    maintenance.py
    plant.py
    aqi_snapshot.py
    daily_plan.py
  schemas/
    room_analysis.py
    daily_plan.py
  jobs/
    polling_loop.py
```

### Two-minute polling and refresh-triggered AQI

Do not use a paid scheduler or external cron service. Use a lightweight polling loop in the backend:

1. Every 2 minutes, read active maintenance and plant-care records from the database.
2. Compare `next_due_at` / `next_check_at` with the current UTC timestamp.
3. Mark due or overdue items and update their status idempotently. Do not create duplicate reminders on every poll.
4. For recurring tasks, calculate the next due time from the last completed timestamp and the configured interval. When the user marks a task complete, save the new `last_completed_at` and calculate the next due time.
5. Do not fetch AQI in this polling loop. Fetch AQI when the user refreshes or opens the app, subject to the provider's rate limits and caching rules.
6. After each AQI fetch, save a timestamped snapshot and compare it with the previous valid reading.
7. If the AQI or relevant pollutant changes materially, invalidate or update the affected parts of the user's plan. Avoid an AI call for insignificant changes.
8. Generate the initial daily plan when needed, then regenerate or selectively update it only when meaningful context changes occur—for example, a significant AQI change, a newly due maintenance task, or an updated household/room profile.

The polling loop only runs while the backend process is alive. Free hosting may sleep or restart, so also execute the due-task check when the user opens the app or makes a relevant API request. Store timestamps in the database so missed polling intervals are recovered on the next request. Use UTC for stored timestamps and convert to the household's local timezone for display and date-based routines.

A two-minute polling interval is a best-effort check frequency, not a guarantee that a task will be processed at the exact due second. The database remains the source of truth.

---

## 9. Privacy, reliability, and safety

- Authenticate users and verify household ownership on every API request.
- Never allow one user to retrieve another household's rooms, routines, or maintenance history.
- Validate image type and size; do not trust file extensions alone.
- Process room photos temporarily and discard them by default.
- Do not put API keys in frontend code.
- Store only the personal data required for the feature.
- Make optional sensitive details genuinely optional.
- Show AQI source, standard, observation time, and missing-data states.
- Do not claim to know indoor AQI without an indoor sensor.
- Do not claim a room photo measures air quality or proves airflow.
- Treat AI output as untrusted until schema-validated and checked against retrieved facts.
- Do not present houseplants as effective substitutes for air filtration.
- Do not use AQI alone to prescribe a particular respirator rating.
- Make reminders editable and explain where their intervals came from.

---

## 11. Recommended MVP order

Build the product in this order to keep the first version achievable:

1. Household onboarding and persistent profile.
2. AQI/weather retrieval with source and timestamp.
3. Maintenance tracker with completion history and due-date calculation.
4. Daily deterministic checks and a basic daily plan.
5. Room photo analysis that stores structured JSON, not photos.
6. Plant records and context-aware plant-care checks.
7. AI-generated personalized plan using the compact household context.
8. Mask guidance backed by curated rules and trusted standards.
9. Notifications, history, budget suggestions, and additional integrations.

The differentiator is not simply showing AQI or chatting with an LLM. It is remembering the household's actual rooms, routines, devices, plants, and maintenance state—and combining that context with current outdoor conditions to produce a useful plan every day.
