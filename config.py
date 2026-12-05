"""Central configuration for RozgarAI. All settings live here."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# --- Secrets (read from .env, never hardcoded) ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

# --- Model settings ---
MODEL_NAME = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
MAX_TOKENS = 4096  # room for tables and CV analysis
MAX_TOOL_ITERATIONS = 8  # safety cap on the agent loop

# --- Upload limits ---
MAX_UPLOAD_MB = 5
ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}

# --- Folders and database ---
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"
DATABASE_DIR = BASE_DIR / "database"
DB_PATH = DATABASE_DIR / "applications.db"

for folder in (UPLOADS_DIR, OUTPUTS_DIR, DATABASE_DIR):
    folder.mkdir(exist_ok=True)
