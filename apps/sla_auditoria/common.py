"""
Common fixtures for SLA Auditoría - db, auth, session, tags, fixtures.
"""

from py4web import DAL, Session, Cache
from py4web.utils.auth import Auth
from pydal.tools.tags import Tags
from .settings import (
    DB_URI,
    SESSION_SECRET,
    SESSION_COOKIE_SAMESITE,
)
from pathlib import Path

# Database - folder should be the directory containing the .db file
DB_FOLDER = Path(DB_URI.replace("sqlite://", "")).parent
db = DAL(DB_URI, folder=str(DB_FOLDER))

# Session (cookie-based, signed and encrypted)
session = Session(
    secret=SESSION_SECRET,
    expiration=3600,  # 1 hour
    same_site=SESSION_COOKIE_SAMESITE,
)

# Cache (simple in-memory LRU)
cache = Cache(size=1000)

# Auth - use defaults, secret is handled by session
auth = Auth(
    session,
    db,
    registration_requires_confirmation=False,
    registration_requires_approval=False,
)

# Enable auth (creates auth_user, auth_attempt, etc. tables)
try:
    auth.enable()
except Exception:
    pass

# Tags fixture for role management
tags = Tags(db.auth_user, "role")

# Fixtures to inject into actions
fixtures = [db, session, auth, tags, cache]

# Role constants
ROLE_ADMIN_TI = "admin_ti"
ROLE_AUDITOR = "auditor"
ROLE_GERENTE = "gerente"
ALL_ROLES = [ROLE_ADMIN_TI, ROLE_AUDITOR, ROLE_GERENTE]


def has_role(user, role: str) -> bool:
    """Check if user has a specific role tag."""
    if not user:
        return False
    user_tags = tags.get(user.get("id"))
    return role in user_tags


def has_any_role(user, roles: list[str]) -> bool:
    """Check if user has any of the given roles."""
    return any(has_role(user, r) for r in roles)


def get_user_role(user) -> str | None:
    """Get the primary role of a user (first match in priority order)."""
    if not user:
        return None
    user_tags = tags.get(user.get("id"))
    for role in [ROLE_ADMIN_TI, ROLE_AUDITOR, ROLE_GERENTE]:
        if role in user_tags:
            return role
    return None


def require_role(*allowed_roles: str):
    """Decorator factory to require specific roles."""
    def decorator(action):
        from py4web import action, redirect, URL
        import functools

        @functools.wraps(action)
        def wrapper(*args, **kwargs):
            from py4web import request
            user = auth.get_user()
            if not user:
                redirect(URL("auth/login"))
            if not has_any_role(user, allowed_roles):
                redirect(URL("index"))  # or 403 page
            return action(*args, **kwargs)
        return wrapper
    return decorator