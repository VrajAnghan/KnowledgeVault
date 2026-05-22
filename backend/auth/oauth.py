# backend/auth/oauth.py
# ============================================================
# Google & GitHub OAuth via Authlib
# ============================================================

from authlib.integrations.starlette_client import OAuth
from backend.auth.config import auth_settings

oauth = OAuth()

# Conditionally register Google OAuth provider if credentials are provided
if auth_settings.GOOGLE_CLIENT_ID and auth_settings.GOOGLE_CLIENT_SECRET:
    oauth.register(
        name="google",
        client_id=auth_settings.GOOGLE_CLIENT_ID,
        client_secret=auth_settings.GOOGLE_CLIENT_SECRET,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

# Conditionally register GitHub OAuth provider if credentials are provided
if auth_settings.GITHUB_CLIENT_ID and auth_settings.GITHUB_CLIENT_SECRET:
    oauth.register(
        name="github",
        client_id=auth_settings.GITHUB_CLIENT_ID,
        client_secret=auth_settings.GITHUB_CLIENT_SECRET,
        access_token_url="https://github.com/login/oauth/access_token",
        access_token_params=None,
        authorize_url="https://github.com/login/oauth/authorize",
        authorize_params=None,
        api_base_url="https://api.github.com/",
        client_kwargs={"scope": "user:email read:user"},
    )
