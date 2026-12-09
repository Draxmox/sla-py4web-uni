"""
Settings for SLA Auditoría Py4web application.
"""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent.parent.parent
APP_DIR = Path(__file__).parent

# Database - SQLite file path
DB_FOLDER = BASE_DIR / "databases"
DB_FOLDER.mkdir(exist_ok=True)
DB_PATH = DB_FOLDER / "sla_auditoria.db"
DB_URI = f"sqlite://{DB_PATH}"

# Py4web settings
SECRET = os.environ.get("PY4WEB_SECRET", "dev-secret-change-in-production")
SESSION_SECRET = os.environ.get("PY4WEB_SESSION_SECRET", "dev-session-secret")

# Auth settings - we use auth_user_tag for roles
# AUTH_USER_FIELDS = []  # No extra fields
# AUTH_USER_TAGS = ["role"]

# Template folder
TEMPLATES_FOLDER = APP_DIR / "templates"

# Static files
STATIC_FOLDER = APP_DIR / "static"

# Session
SESSION_COOKIE_SAMESITE = "Lax"

# Default pagination
DEFAULT_PAGE_SIZE = 25

# Date/Time format for display (UTC stored, displayed in local)
DATETIME_FORMAT = "%Y-%m-%d %H:%M"
DATE_FORMAT = "%Y-%m-%d"