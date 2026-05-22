# backend/auth/middleware.py
# ============================================================
# ASGI Authentication Middleware
# Safe for StreamingResponse (SSE) and WebSocket connections
# ============================================================

import urllib.parse
from starlette.types import ASGIApp, Receive, Scope, Send
from starlette.responses import JSONResponse
from loguru import logger

from backend.auth.config import auth_settings
from backend.auth.jwt_handler import decode_access_token

class AuthASGIMiddleware:
    """
    ASGI Middleware that intercepts incoming requests and verifies JWT tokens.
    Uses Starlette scope to store user context for downstream handlers.
    """
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # We only inspect HTTP and WebSocket requests
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        # If authentication is disabled, pass straight through
        if not auth_settings.is_auth_enabled:
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "")

        # Skip verification for public endpoints, docs, and CORS preflight OPTIONS requests
        if (
            path == "/"
            or path == "/api/health"
            or path.startswith("/api/auth")
            or path in ("/docs", "/redoc", "/openapi.json")
            or method == "OPTIONS"
        ):
            await self.app(scope, receive, send)
            return

        # Extract cookies from headers
        headers = dict(scope.get("headers", []))
        cookie_header = headers.get(b"cookie", b"").decode("utf-8")
        
        # Parse the cookies
        cookies = {}
        if cookie_header:
            for cookie in cookie_header.split(";"):
                parts = cookie.strip().split("=", 1)
                if len(parts) == 2:
                    cookies[parts[0]] = parts[1]
                    
        token = cookies.get("auth_token")
        if token:
            token = urllib.parse.unquote(token)
            
        # If no token is provided, return 401 Unauthorized
        if not token:
            response = JSONResponse(
                status_code=401,
                content={"detail": "Not authenticated (missing auth_token cookie)"}
            )
            await response(scope, receive, send)
            return

        # Decode and validate token
        payload = decode_access_token(token)
        if not payload:
            response = JSONResponse(
                status_code=401,
                content={"detail": "Not authenticated (invalid or expired token)"}
            )
            await response(scope, receive, send)
            return

        # Inject the user ID into the ASGI scope state
        if "state" not in scope:
            scope["state"] = {}
        scope["state"]["user_id"] = payload.get("sub")

        # Let the request proceed
        await self.app(scope, receive, send)
