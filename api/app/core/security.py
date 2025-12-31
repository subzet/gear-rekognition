import secrets
import hashlib
import bcrypt
from datetime import datetime, timedelta, UTC
from typing import Optional, Any, Union
from jose import jwt

from app.config import settings

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    # Bcrypt requires bytes for both password and hash
    password_bytes = plain_password.encode('utf-8')
    # If it's a long password, bcrypt will truncate it anyway, but we 
    # truncate manually to 72 bytes to avoid ValueErrors in some versions.
    password_bytes = password_bytes[:72]
    
    try:
        # Most stored hashes will be strings in the DB, so we encode them
        hash_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    """Generate a password hash."""
    # Bcrypt requires bytes for password
    password_bytes = password.encode('utf-8')
    # Truncate to 72 bytes to match bcrypt algorithm limit and avoid errors
    password_bytes = password_bytes[:72]
    
    # Generate salt and hash
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    
    # Return as string for database storage
    return hashed.decode('utf-8')

def create_access_token(subject: Union[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    Args:
        subject: The subject of the token (usually user ID)
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT token
    """
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(
        to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt

def generate_api_key() -> str:
    """
    Generate a new random API key.
    
    Returns:
        A random API key string (plaintext)
    """
    return f"gr_{secrets.token_urlsafe(32)}"

def get_api_key_hash(api_key: str) -> str:
    """
    Generate a SHA-256 hash of an API key.
    
    Args:
        api_key: The plaintext API key
        
    Returns:
        The SHA-256 hash of the API key
    """
    return hashlib.sha256(api_key.encode()).hexdigest()
