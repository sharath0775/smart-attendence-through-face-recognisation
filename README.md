# Presence — Smart Attendance System

A face-recognition-based classroom attendance system: a camera recognizes
enrolled students, marks their attendance, and instantly notifies a parent
or guardian over Telegram or WhatsApp.

## How it works

1. **Enroll** a student's face (via the server camera or uploaded photos).
   `face_recognition` (dlib) computes a 128-dimension embedding, averaged
   over several samples, and stores it under `data/embeddings/`.
2. **Recognize**: on each attendance scan, the system detects the largest
   face in the frame, computes its embedding, and finds the closest match
   among all enrolled students by Euclidean distance.
3. **Verify**: a match is only accepted above a confidence threshold, isn't
   a duplicate check-in for the same day (cooldown), and passes a basic
   liveness heuristic (frame-to-frame variation, to guard against a static
   photo held up to the camera).
4. **Record & notify**: an `Attendance` row is written to SQLite, and every
   guardian linked to that student is notified over their preferred channel
   (Telegram bot API or WhatsApp via Twilio).

## Project layout

```
backend/
  main.py                 FastAPI app entrypoint
  config.py                Central settings (env-var driven)
  camera/                   Camera capture + face detection
  recognition/              Enrollment, embeddings, recognizer
  attendance/               Attendance recording + verification rules
  database/                 SQLAlchemy models, engine, CRUD queries
  notifications/            Telegram / WhatsApp senders + dispatch manager
  api/                       FastAPI routers (students, attendance, parents)
frontend/                  React + Vite admin console
tests/                      Pytest suite (recognition, attendance, notifications)
data/
  student_faces/            Reference photos captured at enrollment
  embeddings/                Saved face embeddings (.npy), one per student
```

## Getting started

### Backend

```bash
pip install -r requirements.txt   # dlib can take a while to build from source
cd backend
cp .env.example .env              # fill in Telegram/Twilio credentials (optional)
uvicorn main:app --reload
```

The API comes up at `http://localhost:8000`; interactive docs at `/docs`.

> **Note on `dlib`/`face_recognition`:** these are the heaviest dependencies
> here and can take several minutes to compile on some systems. Everything
> that doesn't touch actual face detection (the API, database, attendance
> rules, notifications) works without them — the imports are lazy, so the
> app boots and the non-vision endpoints function even before they're
> installed. Enrollment and recognition endpoints need them at runtime.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Opens at `http://localhost:5173`, proxying `/api` to the backend. Sign in
with any email/password (this demo build has no real auth backend yet —
see `frontend/src/AuthContext.jsx` for where to wire one in).

### Running tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

All 24 tests run without a camera or dlib installed — face detection/embedding
calls are mocked or exercised with synthetic vectors.

## Configuration

All settings live in `backend/config.py` and can be overridden via
environment variables or a `.env` file in `backend/`:

| Variable | Purpose | Default |
|---|---|---|
| `RECOGNITION_TOLERANCE` | Max face distance to count as a match | `0.5` |
| `MIN_CONFIDENCE` | Minimum confidence to accept a match | `0.55` |
| `ATTENDANCE_COOLDOWN_MINUTES` | Prevents duplicate marks | `180` |
| `LATE_CUTOFF_TIME` | Time after which a check-in is "late" | `08:30` |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token for parent notifications | — |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` | Twilio creds for WhatsApp | — |

## Linking a parent's Telegram

1. The parent sends any message to your Telegram bot.
2. Call `GET /api/parents/telegram/pending-chats` to find their `chat_id`.
3. `POST /api/parents` with that `telegram_chat_id` to complete the link.

## Known limitations / next steps

- Liveness detection is a simple frame-variation heuristic, not a
  production-grade anti-spoofing model — don't rely on it alone for
  high-stakes deployments.
- Auth on the frontend is a demo stand-in; add a real login endpoint and
  token-based auth before exposing this beyond a local network.
- The camera modules assume a single server-attached webcam; a multi-camera
  or multi-classroom deployment would need each kiosk to POST snapshots to
  `/api/attendance/mark/upload` instead of relying on a shared server camera.
