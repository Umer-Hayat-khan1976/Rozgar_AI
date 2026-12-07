import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
MAX_TOOL_ROUNDS = int(os.getenv("MAX_TOOL_ROUNDS", "8"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "8"))

UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
DATABASE_DIR = BASE_DIR / "database"
for directory in (UPLOAD_DIR, OUTPUT_DIR, DATABASE_DIR):
    directory.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "applications.db"
