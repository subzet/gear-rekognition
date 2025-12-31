"""
SQLAlchemy declarative base and database utilities.
"""

import uuid
from datetime import datetime, UTC
from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import DeclarativeBase, declared_attr


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


class IDMixin:
    """Mixin to add a UUID primary key ID."""
    @declared_attr
    def id(cls):
        return Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))


class TimestampMixin:
    """Mixin to add created_at, updated_at and deleted_at timestamps."""
    @declared_attr
    def created_at(cls):
        return Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

    @declared_attr
    def updated_at(cls):
        return Column(
            DateTime,
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
            nullable=False
        )

    @declared_attr
    def deleted_at(cls):
        return Column(DateTime, nullable=True)


class BaseModel(Base, IDMixin, TimestampMixin):
    """
    Abstract base model that includes common fields:
    - id (UUID string)
    - created_at
    - updated_at
    - deleted_at (for soft deletes)
    """
    __abstract__ = True
