# backend/auth/config.py
# ============================================================
# Authentication Settings & Configuration
# ============================================================

import os
from dotenv import load_dotenv

load_dotenv()

class AuthSettings:
    # JWT Settings
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "dev_secret_key_change_me_in_production_12345678")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # Default 24 hours
    
    # Session Middleware secret (required for Authlib's state tracking)
    SESSION_SECRET_KEY: str = os.getenv("SESSION_SECRET_KEY", "session_secret_key_change_me_12345678")
    
    # Google OAuth credentials
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    
    # GitHub OAuth credentials
    GITHUB_CLIENT_ID: str = os.getenv("GITHUB_CLIENT_ID", "")
    GITHUB_CLIENT_SECRET: str = os.getenv("GITHUB_CLIENT_SECRET", "")
    
    # Redirect target after successful authentication
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    
    # Explicit disable flag for testing
    AUTH_DISABLED: bool = os.getenv("AUTH_DISABLED", "false").lower() in ("true", "1", "yes")
    
    @property
    def is_oauth_configured(self) -> bool:
        """Check if either Google or GitHub credentials are set up."""
        has_google = bool(self.GOOGLE_CLIENT_ID and self.GOOGLE_CLIENT_SECRET)
        has_github = bool(self.GITHUB_CLIENT_ID and self.GITHUB_CLIENT_SECRET)
        return has_google or has_github

    @property
    def is_auth_enabled(self) -> bool:
        """Check if authentication is active and enabled."""
        if self.AUTH_DISABLED:
            return False
        return True

auth_settings = AuthSettings()
