"""
Central configuration for the Smart Attendance System.
All values can be overridden via environment variables (.env file supported).
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; env vars can still be set manually

BASE_DIR = Path(__file__).resolve().parent.parent  # smart-attendance/


class Settings:
    # ---- Paths ----
    DATA_DIR = BASE_DIR / "data"
    STUDENT_FACES_DIR = DATA_DIR / "student_faces"
    EMBEDDINGS_DIR = DATA_DIR / "embeddings"
    DB_PATH = BASE_DIR / "backend" / "attendance.db"

    # ---- Database ----
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")

    # ---- Camera ----
    CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
    FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", "640"))
    FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", "480"))

    # ---- Face Recognition ----
    FACE_DETECTION_MODEL = os.getenv("FACE_DETECTION_MODEL", "hog")  # 'hog' (CPU) or 'cnn' (GPU)
    RECOGNITION_TOLERANCE = float(os.getenv("RECOGNITION_TOLERANCE", "0.5"))  # lower = stricter
    ENROLLMENT_SAMPLES = int(os.getenv("ENROLLMENT_SAMPLES", "5"))  # frames captured per enrollment
    MIN_CONFIDENCE = float(os.getenv("MIN_CONFIDENCE", "0.55"))  # min match confidence to accept

    # ---- Attendance rules ----
    TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
    ATTENDANCE_COOLDOWN_MINUTES = int(os.getenv("ATTENDANCE_COOLDOWN_MINUTES", "180"))
    SCHOOL_START_TIME = os.getenv("SCHOOL_START_TIME", "08:00")
    LATE_CUTOFF_TIME = os.getenv("LATE_CUTOFF_TIME", "08:30")

    # ---- Notifications: Telegram ----
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    TELEGRAM_API_BASE = "https://api.telegram.org/bot"

    # ---- Notifications: WhatsApp (Twilio) ----
    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

    # ---- API ----
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")

    @classmethod
    def ensure_dirs(cls):
        cls.STUDENT_FACES_DIR.mkdir(parents=True, exist_ok=True)
        cls.EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
