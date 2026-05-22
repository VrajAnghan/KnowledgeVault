# backend/auth/__init__.py
# Package initializer for the authentication module.

from backend.auth.config import auth_settings
from backend.auth.jwt_handler import get_current_user
from backend.auth.middleware import AuthASGIMiddleware
from backend.auth.routes import router as auth_router

__all__ = ["auth_settings", "get_current_user", "AuthASGIMiddleware", "auth_router"]
