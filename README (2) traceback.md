# TraceBack AI — The Lost & Found Detective

A judge-demo web application for the campus Lost & Found challenge. It includes a Flask API, SQLite persistence, a responsive dashboard, report intake, transparent multi-signal candidate scoring, private ownership challenges, one-time recovery passes, an event log, and a map for reports with coordinates.

## What works in this prototype

- Create LOST and FOUND reports, with optional PNG/JPG/JPEG/WEBP photo upload (8 MB max).
- Store item details and private finder challenge answers. The answer is stored as a SHA-256 hash and is never returned by public item APIs.
- Rank possible LOST ↔ FOUND pairs using four visible signals: image perceptual hash, text token overlap, geographic distance, and time difference.
- Display candidate pairs and confidence breakdowns in the web interface.
- Retrieve the finder's verification question, check the submitted answer server-side, and issue a recovery code after a correct answer.
- Validate a recovery code at the desk and prevent a second successful use of the same pass.
- View notifications, workflow logs, and approximate map pins for reports with coordinates.
- Seed two demo pairs on first run so the judges can test the workflow immediately.

## Run locally (Mac)

Python 3.10+ recommended.

```bash
cd TraceBack_AI_JudgeReady
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8000. The first run creates `data/traceback.db` and inserts sample reports.

## Judge demo script (3–5 minutes)

1. Open **Detective Hub** and point out the seeded LOST and FOUND records.
2. Open **AI Matches**. Show the candidate score and the image/text/location/time signal breakdown.
3. Open **Ownership check** and choose the headphones match. The seeded answer is `silver mark`.
4. Submit the answer and show the generated `REC-XXXX` recovery pass.
5. Open **Recovery desk**, enter the pass, and confirm handover. Try the same pass again to show one-time validation.
6. Open **Agent activity** to show the workflow audit log.
7. Open **Campus map** to see reports with coordinates.

Second seeded answer: `white mountain` for the bottle. Demo answers are intentionally simple and must never be used for real reports.

## Deploy to Render (free public URL)

### Before you start

You need a GitHub account and a Render account. This project does not need a paid domain. Render will assign a URL similar to `https://traceback-ai-xxxx.onrender.com`.

### 1. Put the project on GitHub

1. Download and extract `TraceBack_AI_JudgeReady.zip`.
2. Create a **new public or private GitHub repository** named `traceback-ai`.
3. In Terminal, `cd` into the extracted project folder and run:

```bash
git init
git add .
git commit -m "Build TraceBack AI judge-ready prototype"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/traceback-ai.git
git push -u origin main
```

Replace `YOUR_GITHUB_USERNAME` with your GitHub username. If Git asks you to authenticate, complete GitHub's browser sign-in flow.

### 2. Create the Render web service

1. Sign in to https://render.com.
2. Choose **New + → Blueprint** (or **New + → Web Service** if you prefer manual setup).
3. Connect GitHub and select the `traceback-ai` repository.
4. If using Blueprint, Render detects `render.yaml`. Review the service and choose the **Free** instance where available.
5. If creating a Web Service manually, set:
   - Runtime: **Python 3**
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --workers 1 --threads 4 --timeout 120 --access-logfile - --error-logfile -`
   - Health check path: `/api/health`
6. Add environment variables if setting up manually:
   - `SECRET_KEY`: generate a long random value (Render can generate one)
   - `RENDER`: `true`
7. Click **Create Web Service** and wait for the deploy to finish.
8. Open the `onrender.com` URL shown in the Render dashboard.

### 3. Verify the live service

Open these URLs, replacing the host with your Render URL:

- `/` — website
- `/api/health` — should return `{"status":"ok",...}`
- `/api/dashboard` — seeded demo records and matching data

Render free services can spin down after inactivity. The first request after a quiet period may take around a minute while the service wakes up. Open the public URL shortly before your judging slot.

## Important free-hosting limitation

This starter uses SQLite and local image files to keep the project simple and free to deploy. Render's free web-service filesystem is **ephemeral**: the SQLite database and uploaded photos can be reset when the service restarts, redeploys, or is moved to another instance. The app seeds its demo records again when the database is empty, so the demonstration can recover, but reports created by judges are not guaranteed to persist through a restart. Persistent storage and durable image storage require an external managed database/object-storage setup or a paid persistent disk. Do not promise permanent data retention in the hackathon presentation.

## What the matching score means

The displayed score is a transparent heuristic, not a trained AI model:

- Image similarity: 34% (64-bit average perceptual hash; neutral fallback when a photo is absent)
- Text/attribute similarity: 34% (token-set Jaccard overlap)
- Location proximity: 18% (Haversine distance with exponential decay; neutral fallback without coordinates)
- Time proximity: 14% (exponential decay by elapsed hours)

The five named agents are deterministic software workflow stages with event logs. They are not autonomous LLM agents. This distinction is important to explain honestly to judges.

## Before real campus use

This is a hackathon prototype, not a production security system. Before collecting real personal information, add user accounts and role-based access, rate limiting, CSRF protection, durable encrypted storage, private image access, moderation, audit controls, a retention/deletion policy, and human review. Avoid putting real phone numbers or personal details into the public demo. The current public demo endpoints are intentionally simple and are not suitable for a real institution without those controls.

## Project structure

```text
app.py                 Flask API, SQLite schema, scoring and workflow
static/index.html      Dashboard and app screens
static/style.css       Responsive light theme
static/app.js          Frontend interactions
requirements.txt       Python dependencies
render.yaml            Render Blueprint configuration
Procfile               Gunicorn start command
```
