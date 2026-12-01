# Smart Attendance System — DevOps Setup Guide

This guide explains the CI/CD and monitoring setup added to the **Smart Attendance System** in simple terms, without altering your application features, frontend design, SQLite database, or face-recognition data.

---

## 1. DevOps Architecture

```
Developer Push / PR (main)
   ├── GitHub Actions (.github/workflows/ci.yml)
   │      ├── Backend Tests (Python 3.11 + pytest)
   │      ├── Frontend Build (Node 20 + Vite build)
   │      └── Docker Build Validation (backend + frontend, no push)
   │
   └── Jenkins (Jenkinsfile)
          └── Checkout -> Backend Deps -> Tests -> Frontend Deps -> Build
              -> Conditional Docker Build -> Deployment Validation (no auto-deploy)

Docker Compose Stack (docker-compose.yml)
   ├── frontend   (Nginx on port 5173 -> proxies /api/* to backend:8000)
   ├── backend    (FastAPI on port 8000; preserves attendance.db & data/*)
   │                ├── GET /api/health  (container health check)
   │                └── GET /metrics     (Prometheus metrics)
   ├── prometheus (scrapes backend:8000/metrics every 15s; bound to 127.0.0.1:9090)
   └── grafana    (port 3000; auto-loads Prometheus datasource & dashboard)
```

---

## 2. Tools and Their Purposes

| Tool | Purpose in This Project | Key Files |
|---|---|---|
| **GitHub Actions** | Automatically checks backend tests, frontend builds, and Docker builds on every push or pull request to `main`. | `.github/workflows/ci.yml` |
| **Jenkins** | Provides a self-hosted automation pipeline for dependency installs, tests, builds, and safe validation before manual deployment. | `Jenkinsfile` |
| **Prometheus** | Collects live HTTP request counts, latency histograms, response status codes, and target availability from the FastAPI backend. | `backend/metrics.py`, `monitoring/prometheus/prometheus.yml` |
| **Grafana** | Displays visual monitoring charts and health indicators powered by Prometheus, pre-configured on startup. | `monitoring/grafana/provisioning/`, `monitoring/grafana/dashboards/smart-attendance-dashboard.json` |
| **Docker Compose** | Orchestrates the frontend, backend, Prometheus, and Grafana containers while keeping your SQLite DB and face data intact. | `docker-compose.yml` |

---

## 3. GitHub Actions Setup

Workflow file: `.github/workflows/ci.yml`

1. **Triggers:** Runs on `push` and `pull_request` targeting the `main` branch.
2. **Jobs:**
   - `backend-test`: Installs Python 3.11, system build tools for `dlib`/`opencv-python`, `setuptools<81`, and `requirements.txt` (with pip caching), checks syntax and FastAPI routes (`/api/health`, `/metrics`), and runs `pytest tests/ -v`.
   - `frontend-build`: Installs Node.js 20, runs `npm ci` (with npm caching), runs lint if present, and executes `npm run build`.
   - `docker-validate`: Runs after both test/build jobs pass; validates `docker-compose.yml` and builds both Docker images without pushing or deploying.
3. **Connecting GitHub (when you are ready):**
   - This repository currently has no remote configured and no commits pushed.
   - Make sure `backend/.env`, `backend/attendance.db`, and `data/student_faces/*` stay ignored (`.gitignore` already excludes them).
   - Add your GitHub remote (`git remote add origin <your-repo-url>`) and push `main` when you choose.

---

## 4. Jenkins Setup

Pipeline file: `Jenkinsfile`

1. **Create a Pipeline Job in Jenkins:**
   - Open Jenkins → **New Item** → select **Pipeline** → click **OK**.
   - Under **Pipeline**, choose **Pipeline script from SCM** (Git), point it to your repository, set branch `*/main`, and keep Script Path as `Jenkinsfile`.
2. **Pipeline Stages:**
   1. `Checkout`
   2. `Backend Dependency Installation`
   3. `Backend Tests` (fails the build if `pytest` fails)
   4. `Frontend Dependency Installation` (`npm ci`)
   5. `Frontend Build` (`npm run build`)
   6. `Docker Image Build` (automatically checks `docker info`; if Docker Engine is not running, skips cleanly with `[SKIPPED] Docker Engine is unavailable`)
   7. `Deployment Validation` (validates Compose configuration without touching `backend/attendance.db` or auto-deploying to production)
3. **Optional Jenkins Credentials:**
   - Never hardcode secrets in `Jenkinsfile`.
   - To pass a Telegram token during Jenkins validation, add a **Secret text** credential in Jenkins with ID `smart-attendance-telegram-token` and check **USE_JENKINS_TELEGRAM_CREDENTIAL** when triggering a parameterized build.

---

## 5. Prometheus Setup

- **Backend Instrumentation (`backend/metrics.py` & `backend/main.py`):**
  - Middleware records `http_requests_total` (labels: `method`, `endpoint`, `status_code`) and `http_request_duration_seconds` (labels: `method`, `endpoint`).
  - Route paths are normalized using FastAPI route templates (e.g. `/api/students/{student_id}`) and unknown paths become `/unmatched`, so student IDs, names, tokens, and query strings never appear in metrics.
  - Existing `/api/health` remains untouched (`{"status": "ok", "service": "smart-attendance"}`), and `/metrics` scrapes are excluded from application request counters.
- **Prometheus Config (`monitoring/prometheus/prometheus.yml`):**
  - Scrapes `localhost:9090` (Prometheus self-monitoring) and `backend:8000/metrics` every `15s` using Docker's internal service name `backend`.

---

## 6. Grafana Setup

- **Datasource Provisioning (`monitoring/grafana/provisioning/datasources/prometheus.yml`):**
  - Automatically registers `Prometheus` (`http://prometheus:9090`) as the default datasource (`uid: prometheus`).
- **Dashboard Provisioning (`monitoring/grafana/provisioning/dashboards/dashboard.yml`):**
  - Automatically loads dashboards from `/var/lib/grafana/dashboards` into the **Smart Attendance** folder on startup.
- **Dashboard (`monitoring/grafana/dashboards/smart-attendance-dashboard.json`):**
  - Displays:
    - **Backend Availability** (`UP` / `DOWN`)
    - **Total HTTP Requests**
    - **Average Response Duration**
    - **HTTP Error Rate (4xx/5xx)**
    - **HTTP Request Rate by Endpoint**
    - **HTTP Response Status Codes (Rate)**
    - **Average Response Duration Over Time**
    - **Prometheus Target Health** (`up` table across jobs)

---

## 7. Docker Compose Commands

Make sure **Docker Desktop / Docker Engine** is running first, and set your Grafana credentials before starting:

```powershell
# Optional: set Grafana credentials for the current terminal session (override defaults)
$env:GRAFANA_ADMIN_USER="admin"
$env:GRAFANA_ADMIN_PASSWORD="YourStrongPasswordHere"

# Validate the compose file
docker compose config

# Build and start backend, frontend, prometheus, and grafana in the background
docker compose up -d --build

# Check service status and health
docker compose ps

# View logs for a specific service
docker compose logs -f backend
docker compose logs -f prometheus
docker compose logs -f grafana

# Stop all containers (preserves attendance.db, data/, prometheus_data, grafana_data)
docker compose down
```

For Linux hosts passing a physical USB camera (`/dev/video0`):

```bash
docker compose -f docker-compose.yml -f docker-compose.camera.yml up -d --build
```

---

## 8. Monitoring Dashboard & Endpoint Access

| Service | URL | Notes |
|---|---|---|
| **Frontend UI** | http://localhost:5173 | Served by Nginx in Docker (or Vite in local dev) |
| **Backend Health** | http://localhost:8000/api/health | Expected: `{"status":"ok","service":"smart-attendance"}` |
| **Backend Metrics** | http://localhost:8000/metrics | Raw Prometheus text exposition output |
| **Prometheus UI** | http://localhost:9090 | Bound to `127.0.0.1:9090` for local inspection (`/targets`) |
| **Grafana UI** | http://localhost:3000 | Auto-loads **Smart Attendance System Monitoring** as home dashboard |

---

## 9. Required Environment Variables

Configure application secrets in `backend/.env` (never commit this file; see `backend/.env.example`):

| Variable | Where Used | Purpose |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Backend | Bot token for parent Telegram attendance alerts |
| `TWILIO_ACCOUNT_SID` | Backend | Optional Twilio SID for WhatsApp alerts |
| `TWILIO_AUTH_TOKEN` | Backend | Optional Twilio auth token for WhatsApp alerts |
| `TWILIO_WHATSAPP_FROM` | Backend | Twilio WhatsApp sender address |
| `DATABASE_URL` | Backend / Docker | SQLite DB path (Docker sets `sqlite:////app/backend/attendance.db`) |
| `GRAFANA_ADMIN_USER` | Docker Compose | Grafana login username (defaults to `admin` if unset) |
| `GRAFANA_ADMIN_PASSWORD` | Docker Compose | Grafana login password (set a strong password before running Compose) |

---

## 10. Troubleshooting

- **`docker` / Docker Engine unavailable:** Start **Docker Desktop** on Windows and wait until `docker info` succeeds before running `docker compose` commands.
- **`env file ./backend/.env not found` in Docker Compose:** Copy `backend/.env.example` to `backend/.env` and fill in your credentials.
- **`dlib` build fails on Linux:** Ensure `build-essential`, `cmake`, `pkg-config`, `libopenblas-dev`, `liblapack-dev`, and `"setuptools<81"` are installed before `pip install -r requirements.txt` (already configured in `backend/Dockerfile` and `.github/workflows/ci.yml`).
- **Prometheus target shows `DOWN`:** Check `docker compose ps` and `docker compose logs backend` to ensure the `backend` service is healthy and serving `/metrics` on port `8000`.
- **Grafana shows `No data`:** Generate a few requests (for example open `http://localhost:5173` or `http://localhost:8000/api/health`), wait 15–30 seconds for Prometheus to scrape, and verify the Prometheus target is `UP` at `http://localhost:9090/targets`.

---

## 11. Security Precautions

- Never commit `backend/.env`, root `.env`, `backend/attendance.db`, or student photos (`data/student_faces/`) to Git (protected by `.gitignore` and `.dockerignore`).
- Never print `TELEGRAM_BOT_TOKEN`, Twilio tokens, or `GRAFANA_ADMIN_PASSWORD` in CI/Jenkins logs.
- Always set a strong `GRAFANA_ADMIN_PASSWORD` in your environment before running `docker compose up -d`.
- Prometheus port `9090` is bound strictly to `127.0.0.1` so it is not exposed on external network interfaces.
- Automatic production deployment is disabled in both GitHub Actions and Jenkins.
