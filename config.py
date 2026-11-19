import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "multimodal-attendance-secret-key-2026-secure")
    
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
