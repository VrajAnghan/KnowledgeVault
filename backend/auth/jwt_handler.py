# backend/auth/jwt_handler.py
# ============================================================
# JWT Generation, Verification and FastAPI Dependencies
# ============================================================

from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid
from jose import jwt, JWTError
from fastapi import Request, HTTPException, status
from loguru import logger

from backend.auth.config import auth_settings
from backend.services import db
import hashlib
import os

# Mock user definition for development when authentication is disabled
MOCK_USER = {
    "id": uuid.UUID("00000000-0000-0000-0000-000000000000"),
    "email": "dev@knowledgevault.local",
    "name": "Dev User",
    "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=dev",
    "provider": "dev",
    "provider_id": "dev_123456",
    "created_at": datetime.now(timezone.utc),
    "last_login": datetime.now(timezone.utc)
}

# Hashing utilities using standard Python hashlib (PBKDF2 HMAC SHA-256)
def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash password using PBKDF2 HMAC SHA-256."""
    if not salt:
        salt = os.urandom(16).hex()
    pwd_bytes = password.encode('utf-8')
    salt_bytes = bytes.fromhex(salt)
    db_hash = hashlib.pbkdf2_hmac('sha256', pwd_bytes, salt_bytes, 100000)
    return f"{salt}:{db_hash.hex()}"

def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password matches stored hash."""
    try:
        salt, hash_hex = stored_hash.split(':')
        pwd_bytes = password.encode('utf-8')
        salt_bytes = bytes.fromhex(salt)
        db_hash = hashlib.pbkdf2_hmac('sha256', pwd_bytes, salt_bytes, 100000)
        return db_hash.hex() == hash_hex
    except Exception:
        return False

# In-memory user credentials when database is offline: email -> password_hash
_in_memory_credentials = {}

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generate a signed JWT token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        auth_settings.JWT_SECRET_KEY,
        algorithm=auth_settings.JWT_ALGORITHM
    )
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT access token. Returns the payload or None."""
    try:
        payload = jwt.decode(
            token,
            auth_settings.JWT_SECRET_KEY,
            algorithms=[auth_settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError as e:
        logger.warning(f"JWT validation failed: {e}")
        return None

# In-memory user store when database is offline
_in_memory_users = {
    MOCK_USER["id"]: MOCK_USER
}

async def get_user_by_id(user_id: str) -> Optional[dict]:
    """Fetch user from the database by UUID or fallback to in-memory store."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        return None
        
    if uid in _in_memory_users:
        return _in_memory_users[uid]

    pool = await db.get_pool()
    if pool is None:
        # DB offline fallback: make a generic user matching the requested ID
        user = MOCK_USER.copy()
        user["id"] = uid
        _in_memory_users[uid] = user
        return user

    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM users WHERE id = $1", uid)
        if row:
            return dict(row)
    return None

async def create_or_update_user(
    provider: str,
    provider_id: str,
    email: Optional[str] = None,
    name: Optional[str] = None,
    avatar_url: Optional[str] = None
) -> dict:
    """Create a new user or update an existing one upon OAuth callback."""
    pool = await db.get_pool()
    if pool is None:
        # Generate a deterministic UUID from provider and provider_id
        seed = f"{provider}:{provider_id}".encode()
        h = hashlib.md5(seed).hexdigest()
        deterministic_uuid = uuid.UUID(h)
        
        # Check if user already in memory
        if deterministic_uuid in _in_memory_users:
            user = _in_memory_users[deterministic_uuid]
            if email:
                user["email"] = email
            if name:
                user["name"] = name
            if avatar_url:
                user["avatar_url"] = avatar_url
            user["last_login"] = datetime.now(timezone.utc)
        else:
            user = {
                "id": deterministic_uuid,
                "email": email or f"{provider_id}@{provider}.local",
                "name": name or f"{provider} User",
                "avatar_url": avatar_url or f"https://api.dicebear.com/7.x/bottts/svg?seed={provider_id}",
                "provider": provider,
                "provider_id": provider_id,
                "created_at": datetime.now(timezone.utc),
                "last_login": datetime.now(timezone.utc)
            }
            _in_memory_users[deterministic_uuid] = user
        return user

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM users WHERE provider = $1 AND provider_id = $2",
            provider, provider_id
        )
        if row:
            updated_row = await conn.fetchrow(
                """
                UPDATE users
                SET email = COALESCE($1, email),
                    name = COALESCE($2, name),
                    avatar_url = COALESCE($3, avatar_url),
                    last_login = CURRENT_TIMESTAMP
                WHERE provider = $4 AND provider_id = $5
                RETURNING *
                """,
                email, name, avatar_url, provider, provider_id
            )
            return dict(updated_row)
        else:
            new_row = await conn.fetchrow(
                """
                INSERT INTO users (email, name, avatar_url, provider, provider_id)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING *
                """,
                email, name, avatar_url, provider, provider_id
            )
            return dict(new_row)

async def get_current_user(request: Request) -> Optional[dict]:
    """
    FastAPI dependency to extract and verify the current user.
    If auth is disabled (local dev, missing keys), returns MOCK_USER.
    """
    if not auth_settings.is_auth_enabled:
        return MOCK_USER

    token = request.cookies.get("auth_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated (missing auth_token cookie)",
        )

    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated (invalid or expired token)",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated (invalid token payload)",
        )

    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user

async def init_auth_db():
    """Ensure the password_hash column exists on the users table."""
    pool = await db.get_pool()
    if pool is not None:
        try:
            async with pool.acquire() as conn:
                await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT;")
                logger.info("Checked/Added password_hash column to users table.")
        except Exception as e:
            logger.error(f"Error checking/adding password_hash column: {e}")

async def get_user_by_email(email: str) -> Optional[dict]:
    """Fetch user by email (either db or in-memory)."""
    pool = await db.get_pool()
    if pool is None:
        # Search in-memory users
        for user in _in_memory_users.values():
            if user.get("email") == email:
                return user
        return None

    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM users WHERE email = $1", email)
        if row:
            return dict(row)
    return None

async def register_credentials_user(email: str, password: str, name: Optional[str] = None) -> dict:
    """Register a new user with email and password."""
    existing_user = await get_user_by_email(email)
    if existing_user:
        raise ValueError("User with this email already exists")

    pwd_hash = hash_password(password)
    display_name = name or email.split("@")[0].capitalize()
    avatar_url = f"https://api.dicebear.com/7.x/bottts/svg?seed={email}"

    pool = await db.get_pool()
    if pool is None:
        # DB offline fallback: store in-memory
        seed = f"credentials:{email}".encode()
        h = hashlib.md5(seed).hexdigest()
        uid = uuid.UUID(h)

        user = {
            "id": uid,
            "email": email,
            "name": display_name,
            "avatar_url": avatar_url,
            "provider": "credentials",
            "provider_id": email,
            "created_at": datetime.now(timezone.utc),
            "last_login": datetime.now(timezone.utc)
        }
        _in_memory_users[uid] = user
        _in_memory_credentials[email] = pwd_hash
        return user

    # DB online
    async with pool.acquire() as conn:
        new_row = await conn.fetchrow(
            """
            INSERT INTO users (email, name, avatar_url, provider, provider_id, password_hash)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING *
            """,
            email, display_name, avatar_url, "credentials", email, pwd_hash
        )
        return dict(new_row)

async def authenticate_credentials_user(email: str, password: str) -> dict:
    """Authenticate a user using email and password. Returns user dict or raises ValueError."""
    user = await get_user_by_email(email)
    if not user:
        raise ValueError("Invalid email or password")

    pool = await db.get_pool()
    if pool is None:
        # Check in-memory credentials
        pwd_hash = _in_memory_credentials.get(email)
        if not pwd_hash or not verify_password(password, pwd_hash):
            raise ValueError("Invalid email or password")
        
        user["last_login"] = datetime.now(timezone.utc)
        return user

    # DB online
    pwd_hash = user.get("password_hash")
    if not pwd_hash or not verify_password(password, pwd_hash):
        raise ValueError("Invalid email or password")

    async with pool.acquire() as conn:
        updated_row = await conn.fetchrow(
            """
            UPDATE users
            SET last_login = CURRENT_TIMESTAMP
            WHERE id = $1
            RETURNING *
            """,
            user["id"]
        )
        return dict(updated_row)
