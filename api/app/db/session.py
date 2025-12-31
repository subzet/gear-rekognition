"""
Database session management following official Turso recommendations.
Uses synchronous SQLAlchemy engines which are natively supported by the libsql dialect.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from typing import Generator
from app.config import settings
from pathlib import Path

def create_turso_engine():
    """
    Create a SQLAlchemy engine based on the environment and Turso configuration.
    Follows: https://docs.turso.tech/sdk/python/orm/sqlalchemy
    """
    db_url = settings.database_url
    connect_args = {}
    
    # 1. Local Development (file:...)
    if db_url.startswith("file:"):
        local_path = db_url.replace("file:", "")
        # Ensure directory exists
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        engine_url = f"sqlite+libsql:///{local_path}"
        print(f"📦 Database: Local SQLite ({local_path})")

    # 2. Embedded Replicas (Staging/Prod with local cache)
    elif settings.USE_DB_REPLICA:
        replica_path = settings.DB_REPLICA_PATH
        Path(replica_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Embedded replicas also use the sync_url parameter
        engine_url = f"sqlite+libsql:///{replica_path}"
        connect_args = {
            "sync_url": db_url,
            "auth_token": settings.TURSO_AUTH_TOKEN,
        }
        print(f"🚀 Database: Turso Embedded Replica ({replica_path} <-> {db_url})")

    # 3. Remote Only (Direct connection)
    else:
        # The official Turso recommendation is sqlite+libsql://[url]?secure=true
        url = db_url
        if not url.startswith("libsql://") and not url.startswith("https://"):
            url = f"libsql://{url}"
            
        # Add secure=true if not present to avoid 301 redirects
        if "?" not in url:
            url = f"{url}?secure=true"
        elif "secure=" not in url:
            url = f"{url}&secure=true"
            
        engine_url = f"sqlite+{url}"
        connect_args = {
            "auth_token": settings.TURSO_AUTH_TOKEN,
        }
        print(f"🌐 Database: Turso Remote ({url.split('?')[0]})")

    return create_engine(
        engine_url,
        connect_args=connect_args,
        echo=settings.DEBUG,
        poolclass=NullPool,  # Recommended for serverless/Turso
    )

# Create the global engine
engine = create_turso_engine()

# Create session factory
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

def get_db() -> Generator[Session, None, None]:
    """
    Dependency for database sessions.
    FastAPI will run this in a threadpool because it's a sync generator.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
