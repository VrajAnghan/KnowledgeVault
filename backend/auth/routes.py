# backend/auth/routes.py
# ============================================================
# Authentication API Routes
# ============================================================

from fastapi import APIRouter, Request, HTTPException, status, Depends, Response
from fastapi.responses import RedirectResponse
from loguru import logger

from pydantic import BaseModel
from typing import Optional
from backend.auth.oauth import oauth
from backend.auth.config import auth_settings
from backend.auth.jwt_handler import (
    create_or_update_user,
    create_access_token,
    get_current_user,
    register_credentials_user,
    authenticate_credentials_user,
)

class CredentialsRequest(BaseModel):
    email: str
    password: str

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: Optional[str] = None

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.get("/config")
async def get_auth_config():
    """
    Returns authentication configurations and available OAuth providers.
    """
    providers = []
    if auth_settings.GOOGLE_CLIENT_ID and auth_settings.GOOGLE_CLIENT_SECRET:
        providers.append("google")
    if auth_settings.GITHUB_CLIENT_ID and auth_settings.GITHUB_CLIENT_SECRET:
        providers.append("github")
    return {
        "auth_enabled": auth_settings.is_auth_enabled,
        "providers": providers
    }


@router.post("/register")
async def register(req: RegisterRequest, response: Response):
    """
    Register a new user with email and password and set the auth cookie.
    """
    email = req.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email address format"
        )
    if len(req.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long"
        )
        
    try:
        user = await register_credentials_user(email, req.password, req.name)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
    access_token = create_access_token(data={"sub": str(user["id"])})
    response.set_cookie(
        key="auth_token",
        value=access_token,
        httponly=True,
        max_age=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=False,
    )
    return {
        "id": str(user["id"]),
        "email": user["email"],
        "name": user["name"],
        "avatar_url": user["avatar_url"],
        "provider": user["provider"],
    }


@router.post("/login/credentials")
async def login_credentials(req: CredentialsRequest, response: Response):
    """
    Authenticate email and password and return a JWT cookie.
    """
    email = req.email.strip().lower()
    try:
        user = await authenticate_credentials_user(email, req.password)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

    access_token = create_access_token(data={"sub": str(user["id"])})
    response.set_cookie(
        key="auth_token",
        value=access_token,
        httponly=True,
        max_age=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=False,
    )
    return {
        "id": str(user["id"]),
        "email": user["email"],
        "name": user["name"],
        "avatar_url": user["avatar_url"],
        "provider": user["provider"],
    }


@router.get("/login/{provider}")
async def login(provider: str, request: Request):
    """
    Redirect the user to the specified OAuth provider (google or github).
    """
    if provider not in ("google", "github"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth provider. Choose 'google' or 'github'."
        )
    
    client = getattr(oauth, provider, None)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth provider '{provider}' is not configured on the backend."
        )
        
    redirect_uri = request.url_for("auth_callback", provider=provider)
    # Ensure redirect_uri scheme matches requests (e.g. force HTTPS behind reverse proxy if needed)
    # For local dev uvicorn/http works fine.
    logger.info(f"Initiating OAuth flow for provider: {provider}, redirecting to: {redirect_uri}")
    return await client.authorize_redirect(request, redirect_uri)


@router.get("/callback/{provider}", name="auth_callback")
async def auth_callback(provider: str, request: Request):
    """
    Handles the OAuth callback from the provider.
    Registers/updates the user, sets an httpOnly JWT cookie, and redirects to the frontend.
    """
    if provider not in ("google", "github"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth provider."
        )
        
    client = getattr(oauth, provider, None)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth provider '{provider}' is not configured."
        )
        
    try:
        token = await client.authorize_access_token(request)
    except Exception as e:
        logger.error(f"Failed to authorize access token from {provider}: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"OAuth authentication failed: {e}"
        )
        
    email = None
    name = None
    avatar_url = None
    provider_id = None

    if provider == "google":
        user_info = token.get("userinfo")
        if not user_info:
            logger.warning("No userinfo in google token. Attempting fallback parse.")
        else:
            provider_id = user_info.get("sub")
            email = user_info.get("email")
            name = user_info.get("name")
            avatar_url = user_info.get("picture")
            
    elif provider == "github":
        # Query GitHub API for user info
        resp = await client.get("user", token=token)
        if resp.status_code == 200:
            user_data = resp.json()
            provider_id = str(user_data.get("id"))
            name = user_data.get("name") or user_data.get("login")
            avatar_url = user_data.get("avatar_url")
            
            # Query GitHub API for primary email (which might be private)
            email_resp = await client.get("user/emails", token=token)
            if email_resp.status_code == 200:
                emails = email_resp.json()
                for e in emails:
                    if e.get("primary"):
                        email = e.get("email")
                        break
                if not email and emails:
                    email = emails[0].get("email")

    if not provider_id:
        logger.error(f"Could not retrieve user identifier from provider {provider}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not retrieve unique user identifier from provider."
        )

    # Sync user with database
    user = await create_or_update_user(
        provider=provider,
        provider_id=provider_id,
        email=email,
        name=name,
        avatar_url=avatar_url
    )
    
    # Generate application JWT access token
    access_token = create_access_token(data={"sub": str(user["id"])})
    
    # Prepare redirect response to the Frontend URL
    response = RedirectResponse(url=auth_settings.FRONTEND_URL)
    
    # Set the JWT as an httpOnly cookie
    response.set_cookie(
        key="auth_token",
        value=access_token,
        httponly=True,
        max_age=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=False,  # Set to True in production with HTTPS
    )
    
    logger.info(f"Successfully authenticated user {user['id']} via {provider}. Redirecting to frontend.")
    return response


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    """
    Get current logged in user's profile details.
    """
    return {
        "id": str(current_user["id"]),
        "email": current_user["email"],
        "name": current_user["name"],
        "avatar_url": current_user["avatar_url"],
        "provider": current_user["provider"],
        "created_at": current_user["created_at"],
        "last_login": current_user["last_login"],
    }


@router.post("/logout")
async def logout(response: Response):
    """
    Clear the authentication cookie to log the user out.
    """
    response.delete_cookie("auth_token")
    return {"message": "Successfully logged out"}
