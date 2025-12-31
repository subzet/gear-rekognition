from typing import Optional
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer, APIKeyHeader
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.config import settings
from app.db.session import get_db
from app.db.models.user import User
from app.db.models.api_key import ApiKey
from app.core.security import get_api_key_hash
from app.services.user_service import UserService

# OAuth2 implementation for JWT
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login",
    auto_error=False
)

# API Key header implementation
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def get_current_user_jwt(
    db: Session = Depends(get_db),
    token_header: Optional[str] = Depends(oauth2_scheme),
    token_query: Optional[str] = Query(None, alias="token")
) -> Optional[User]:
    """Validate JWT token and return the current user."""
    token = token_header or token_query
    if not token:
        return None
        
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
    except JWTError:
        return None

    user_service = UserService(db)
    user = user_service.get_user(user_id)
    return user if user and user.is_active else None

def get_current_user_api_key(
    db: Session = Depends(get_db),
    api_key: Optional[str] = Depends(api_key_header)
) -> Optional[User]:
    """Validate API key and return the associated user."""
    if not api_key:
        return None

    key_hash = get_api_key_hash(api_key)
    
    result = db.execute(
        select(ApiKey).where(
            ApiKey.key_hash == key_hash,
            ApiKey.is_active == True
        )
    )
    db_api_key = result.scalar_one_or_none()
    
    if not db_api_key:
        return None

    user_result = db.execute(
        select(User).where(User.id == db_api_key.user_id)
    )
    user = user_result.scalar_one_or_none()
    
    return user if user and user.is_active else None

def get_current_user(
    user_jwt: Optional[User] = Depends(get_current_user_jwt),
    user_api: Optional[User] = Depends(get_current_user_api_key)
) -> User:
    """
    Get user authenticated via either JWT or API Key.
    Raises 401 if not authenticated.
    """
    user = user_jwt or user_api
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer or X-API-Key"},
        )
    return user
