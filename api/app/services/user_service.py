"""
User Service
Handles CRUD operations for users.
"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.user import User
from app.core.security import get_password_hash


class UserService:
    """Service for managing users."""

    def __init__(self, db: Session):
        """
        Initialize user service.

        Args:
            db: Database session
        """
        self.db = db

    def get_user(self, user_id: str) -> Optional[User]:
        """
        Get a user by ID.

        Args:
            user_id: User ID

        Returns:
            User instance if found, None otherwise
        """
        result = self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Get a user by email.

        Args:
            email: User email

        Returns:
            User instance if found, None otherwise
        """
        result = self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    def get_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """
        Get a list of users.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of User instances
        """
        result = self.db.execute(select(User).offset(skip).limit(limit))
        return list(result.scalars().all())

    def get_user_by_external_id(self, provider: str, external_id: str) -> Optional[User]:
        """
        Get a user by provider and external ID.

        Args:
            provider: Provider name (e.g., 'github', 'google')
            external_id: ID from the provider
        """
        result = self.db.execute(
            select(User).where(
                User.provider == provider,
                User.external_id == external_id
            )
        )
        return result.scalar_one_or_none()

    def create_user(
        self,
        email: str,
        password: Optional[str] = None,
        name: Optional[str] = None,
        provider: str = "local",
        external_id: Optional[str] = None,
    ) -> User:
        """
        Create a new user.

        Args:
            email: User email
            password: User password (optional for OAuth)
            name: User name (optional)
            provider: Provider name
            external_id: External provider ID (optional)

        Returns:
            Created User instance
        """
        user = User(
            email=email,
            password_hash=get_password_hash(password) if password else None,
            name=name,
            provider=provider,
            external_id=external_id,
        )

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        return user

    def update_user(
        self,
        user_id: str,
        email: Optional[str] = None,
        password: Optional[str] = None,
        name: Optional[str] = None,
        is_active: Optional[bool] = None,
        email_verified: Optional[bool] = None,
    ) -> Optional[User]:
        """
        Update a user.

        Args:
            user_id: User ID
            email: New email (optional)
            password: New password (optional)
            name: New name (optional)
            is_active: New active status (optional)
            email_verified: New email verification status (optional)

        Returns:
            Updated User instance if found, None otherwise
        """
        user = self.get_user(user_id)
        if not user:
            return None

        if email is not None:
            user.email = email
        if password is not None:
            user.password_hash = get_password_hash(password)
        if name is not None:
            user.name = name
        if is_active is not None:
            user.is_active = is_active
        if email_verified is not None:
            user.email_verified = email_verified

        self.db.commit()
        self.db.refresh(user)

        return user

    def delete_user(self, user_id: str) -> bool:
        """
        Delete a user.

        Args:
            user_id: User ID

        Returns:
            True if user was deleted, False otherwise
        """
        user = self.get_user(user_id)
        if not user:
            return False

        self.db.delete(user)
        self.db.commit()
        return True
