# FitTrack

FitTrack is a private Streamlit proof of concept for logging workouts, Indian meals, water and recovery. It uses a dark interface and supports blank tester profiles and profiles with fictional history.

## Run locally

Use Python 3.12. From the project folder, create a virtual environment and install the dependencies.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python store.py demo-sam Sam --seed-days 30
python store.py tester-01 Tester
python -m streamlit run app.py
```

Each provision command prints a randomly generated access key once. Sign in with the username and its key. Use one account per tester for separate histories. The same credentials open the same data on every device. Names are display names. Tester usernames must be unique and use letters, digits or hyphens. Use 0, 30 or 90 for the number of fictional days. Zero starts with an empty profile and optional onboarding.

## Features

| Screen | What testers can do |
| --- | --- |
| Home | See the weekly schedule, today’s workout, recent sleep and daily logging summary. |
| Workout | Copy editable home or gym plans, configure weekly exercises and targets, move a workout to a rest day, create custom exercises and log quick completion or detailed sets. Saved sets survive a new browser session. |
| Nutrition | Log vegetarian and non-vegetarian foods, adjust portions, add private foods with custom macros, reuse meals and track water. |
| Recovery | Estimate sleep duration from bedtime, wake time and time awake, then log sleep quality, energy and soreness. Set the same-day option for bedtimes after midnight. |
| Progress | Review completed workouts, heaviest logged sets, sleep and hydration across 7, 30 or 90 days. |
| Profile | Edit preferences, submit feedback, sign out or reset a seeded profile to fictional history. |

Food values in the starter catalog are illustrative per-serving estimates for the POC. Homemade dishes and serving sizes vary. The app displays logged totals without prescribing nutrition or recovery targets. Calendar dates use India time. The rest timer is tied to the current browser session. A user can record one workout per calendar day.

## Storage and private deployment

Local data defaults to `fittrack.sqlite3`. Each tester has an independent versioned record. The service scopes reads and writes by the signed-in tester, keeps snapshots for logged workouts and food portions, and rejects stale writes from another browser tab. Provisioning stores a digest of the random key.

For a private cloud trial, use a private repository and an invite-only Streamlit Community Cloud app. Create a Supabase PostgreSQL database and put its TLS connection string in the hosting secrets as the top-level key `FITTRACK_DATABASE_URL`. Use a `postgresql+psycopg://` URL and use the same database URL in the shell used for account provisioning. Keep credentials outside source control. For the first private deployment, smoke-test the database connection and access with two separate tester accounts before collecting real logs. The Supabase and cloud paths still need end-to-end verification.

The initial schema stores each tester’s fitness data in a JSON column. This keeps setup small for the demo and differs from the proposed normalized schema. Sleep and workout reminders, trainer tools, registration and offline logging are deferred. Detailed exercise illustrations, richer progress views and the final product overview can follow after the working app is reviewed.
