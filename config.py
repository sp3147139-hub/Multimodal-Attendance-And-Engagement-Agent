import os
import secrets
import logging
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

_env_secret = os.getenv("SECRET_KEY")
_flask_env = os.getenv("FLASK_ENV", "development").lower()

# Enforce secure secret key management across environments
if not _env_secret or _env_secret in ("multimodal-attendance-secret-key-2026-secure", "change_me_to_a_secure_random_key_in_production"):
    if _flask_env == "production":
        raise RuntimeError("FATAL: Insecure or default SECRET_KEY detected in production environment! Set a cryptographically strong SECRET_KEY.")
    else:
        _active_secret = _env_secret or secrets.token_hex(32)
else:
    _active_secret = _env_secret

class Config:
    SECRET_KEY = _active_secret
    
    # Database configuration
    INSTANCE_DIR = BASE_DIR / "instance"
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{INSTANCE_DIR / 'attendance_agent.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload and generated directories
    UPLOAD_FOLDER = BASE_DIR / "uploads"
    VIDEOS_FOLDER = UPLOAD_FOLDER / "videos"
    AUDIO_FOLDER = UPLOAD_FOLDER / "audio"
    STUDENTS_FOLDER = UPLOAD_FOLDER / "students"
    REPORTS_FOLDER = BASE_DIR / "generated_reports"
    
    for folder in [UPLOAD_FOLDER, VIDEOS_FOLDER, AUDIO_FOLDER, STUDENTS_FOLDER, REPORTS_FOLDER]:
        folder.mkdir(parents=True, exist_ok=True)

    MAX_CONTENT_LENGTH = 150 * 1024 * 1024  # 150 MB max upload
    ALLOWED_VIDEO_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}
    ALLOWED_AUDIO_EXTENSIONS = {"wav", "mp3", "ogg", "aac", "m4a"}
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg"}

    # Computer Vision & Presence Detection Parameters
    SUSTAINED_PRESENCE_SECONDS = float(os.getenv("SUSTAINED_PRESENCE_SECONDS", 3.0))
    FACE_CONFIDENCE_THRESHOLD = float(os.getenv("FACE_CONFIDENCE_THRESHOLD", 0.6))
    
    # Google Gemini Configuration
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    
    # Privacy Settings
    PRIVACY_CONSENT_REQUIRED = True
    ANONYMIZE_METRICS_FOR_AI = True

    # Session Security Settings
    SESSION_LIFETIME_MINUTES = int(os.getenv("SESSION_LIFETIME_MINUTES", 30))
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=SESSION_LIFETIME_MINUTES)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
