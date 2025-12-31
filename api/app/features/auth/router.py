from datetime import timedelta
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
import httpx
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.config import settings
from app.db.session import get_db
from app.db.models.user import User
from app.db.models.api_key import ApiKey
from app.core.security import (
    verify_password, 
    create_access_token, 
    generate_api_key, 
    get_api_key_hash
)
from app.services.user_service import UserService
from app.features.auth.schemas import (
    Token, 
    UserRegister, 
    UserResponse, 
    ApiKeyCreate, 
    ApiKeyResponse
)
from app.features.auth.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse)
def register(
    user_in: UserRegister,
    db: Session = Depends(get_db)
) -> Any:
    """Register a new user."""
    user_service = UserService(db)
    user = user_service.get_user_by_email(user_in.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The user with this email already exists in the system.",
        )
    user = user_service.create_user(
        email=user_in.email,
        password=user_in.password,
        name=user_in.name
    )
    return user


@router.post("/login", response_model=Token)
def login(
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """Login with email and password to get a JWT token."""
    user_service = UserService(db)
    user = user_service.get_user_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    elif not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return {
        "access_token": create_access_token(
            user.id, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def read_user_me(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get the current authenticated user profile."""
    return current_user


@router.post("/api-keys", response_model=ApiKeyResponse)
def create_user_api_key(
    key_in: ApiKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Create a new API key for the current user."""
    plaintext_key = generate_api_key()
    key_hash = get_api_key_hash(plaintext_key)
    prefix = plaintext_key[:8]
    
    api_key = ApiKey(
        user_id=current_user.id,
        key_hash=key_hash,
        key_prefix=prefix,
        name=key_in.name
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    return {
        "id": api_key.id,
        "name": api_key.name,
        "key": plaintext_key,
        "prefix": api_key.key_prefix,
        "created_at": api_key.created_at.isoformat(),
        "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None
    }


@router.get("/api-keys", response_model=List[ApiKeyResponse])
def list_user_api_keys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """List all API keys for the current user."""
    result = db.execute(
        select(ApiKey).where(ApiKey.user_id == current_user.id)
    )
    keys = result.scalars().all()
    
    return [
        {
            "id": key.id,
            "name": key.name,
            "key": "****************", # Don't return hash or key
            "prefix": key.key_prefix,
            "created_at": key.created_at.isoformat(),
            "expires_at": key.expires_at.isoformat() if key.expires_at else None
        }
        for key in keys
    ]


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_api_key(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> None:
    """Revoke an API key."""
    result = db.execute(
        select(ApiKey).where(
            ApiKey.id == key_id,
            ApiKey.user_id == current_user.id
        )
    )
    api_key = result.scalar_one_or_none()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
        
    db.delete(api_key)
    db.commit()
    return None


@router.get("/github/login")
def github_login():
    """Redirect to GitHub for authentication."""
    if not settings.GITHUB_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="GitHub OAuth is not configured"
        )
    
    github_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.GITHUB_REDIRECT_URI}"
        f"&scope=user:email"
    )
    return RedirectResponse(github_url)


@router.get("/github/callback")
async def github_callback(
    code: str,
    db: Session = Depends(get_db)
):
    """Handle GitHub OAuth callback."""
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="GitHub OAuth is not configured"
        )

    # 1. Exchange code for access token
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
            headers={"Accept": "application/json"},
        )
        token_data = token_response.json()
        
        if "error" in token_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=token_data.get("error_description", "Failed to get access token")
            )
            
        access_token = token_data.get("access_token")
        
        # 2. Get user data from GitHub
        user_response = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        github_user = user_response.json()
        github_id = str(github_user.get("id"))
        
        # 3. Get user email (might be private)
        email_response = await client.get(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        emails = email_response.json()
        primary_email = next((e["email"] for e in emails if e["primary"]), emails[0]["email"])

    # 4. Find or create user in DB
    user_service = UserService(db)
    user = user_service.get_user_by_external_id(provider="github", external_id=github_id)
    
    if not user:
        # Check if user with this email already exists
        user = user_service.get_user_by_email(primary_email)
        if user:
            # Link existing account to GitHub
            user.provider = "github"
            user.external_id = github_id
            db.commit()
        else:
            # Create new user
            user = user_service.create_user(
                email=primary_email,
                name=github_user.get("name") or github_user.get("login"),
                provider="github",
                external_id=github_id
            )

    # 5. Generate JWT and redirect back to frontend
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    jwt_token = create_access_token(
        user.id, expires_delta=access_token_expires
    )
    
    # In a real app, you'd redirect to a frontend page that handles the token
    # For now, let's assume the frontend is at http://localhost:3000
    frontend_url = f"http://localhost:3000/auth/callback?token={jwt_token}"
    return RedirectResponse(frontend_url)

