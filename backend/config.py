
"""
StudyPilot - Configuration Module

Purpose:
Centralize application settings, environment variables,
AI provider keys, and document storage paths.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


# 1. Find the root directory of StudyPilot
BASE_DIR = Path(__file__).resolve().parent.parent


# 2. Load environment variables from .env
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)


# 3. Application configuration
APP_NAME = "StudyPilot"

APP_ENV = os.getenv("APP_ENV", "development")

DEBUG = APP_ENV == "development"


# 4. AI provider API keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# 5. Document upload configuration
MAX_UPLOAD_SIZE_MB = 10

ALLOWED_FILE_TYPES = [".pdf", ".txt"]


# 6. Data storage paths
DATA_DIR = BASE_DIR / "data"

UPLOAD_DIR = DATA_DIR / "uploads"

PROCESSED_DIR = DATA_DIR / "processed"


# 7. Create storage directories automatically
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
