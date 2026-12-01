"""
Smart Attendance System — FastAPI application entrypoint.

Run with:
    cd backend
    uvicorn main:app --reload --host 127.0.0.1 --port 8000
(from within the backend/ directory, so relative imports resolve)
"""
import logging
import sys
from pathlib import Path

# Ensure backend/ is on sys.path so 'config', 'database', etc. resolve
# regardless of the directory uvicorn is launched from.
_backend_dir = str(Path(__file__).resolve().parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database.database import init_db
from api import students, attendance, parents
from metrics import metrics_middleware, metrics_response

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Smart Attendance System",
    description="Face-recognition-based classroom attendance with real-time parent notifications.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(metrics_middleware)

app.include_router(students.router)
app.include_router(attendance.router)
app.include_router(parents.router)


@app.on_event("startup")
def on_startup():
    init_db()
    logger.info("Database initialized at %s", settings.DATABASE_URL)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "smart-attendance"}


@app.get("/metrics", tags=["monitoring"])
def prometheus_metrics():
    return metrics_response()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
