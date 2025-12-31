"""Alembic environment configuration for migrations."""

from logging.config import fileConfig
from sqlalchemy import pool, create_engine
from sqlalchemy.engine import Connection
from alembic import context

# Import your Base and all models
from app.db.base import Base
import app.db.models  # This ensures all models are registered with Base

# Import settings
from app.config import settings

# Alembic Config object
config = context.config

# Override sqlalchemy.url with our database URL from settings
db_url = settings.database_url
config.set_main_option("sqlalchemy.url", db_url)

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Add your model's MetaData object here for 'autogenerate' support
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with connection."""
    context.configure(
        connection=connection, 
        target_metadata=target_metadata,
        render_as_batch=True,  # Crucial for SQLite/Turso support
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    db_url = settings.database_url
    
    # 1. Local SQLite
    if db_url.startswith("file:"):
        local_path = db_url.replace("file:", "")
        sync_url = f"sqlite+libsql:///{local_path}"
        connect_args = {}
        print(f"📦 Migrating Local SQLite: {local_path}")
    
    # 2. Turso (Remote or Replica)
    else:
        # The official Turso recommendation for SQLAlchemy:
        # engine = create_engine(f"sqlite+{TURSO_DATABASE_URL}?secure=true", ...)
        url = db_url
        if not url.startswith("libsql://") and not url.startswith("https://"):
            url = f"libsql://{url}"
            
        # Strip regional part for migrations to avoid 301/308 redirects on write operations
        if '.turso.io' in url:
            proto_part = ""
            host_part = url
            for p in ["libsql://", "https://"]:
                if url.startswith(p):
                    proto_part = p
                    host_part = url[len(p):]
                    break
            
            parts = host_part.split('.')
            if len(parts) > 3: # e.g., db.region.turso.io -> db.turso.io
                try:
                    turso_idx = parts.index('turso')
                    if turso_idx > 1:
                        new_parts = parts[:turso_idx-1] + parts[turso_idx:]
                        host_part = '.'.join(new_parts)
                        url = f"{proto_part}{host_part}"
                        print(f"INFO: Regional URL detected. Targeting primary: {host_part}")
                except ValueError:
                    pass

        # Add secure=true if not present to avoid 301 redirects
        if "?" not in url:
            url = f"{url}?secure=true"
        elif "secure=" not in url:
            url = f"{url}&secure=true"

        sync_url = f"sqlite+{url}"
        connect_args = {"auth_token": settings.TURSO_AUTH_TOKEN}
        print(f"🌐 Migrating Turso Remote: {url.split('?')[0]}")

    connectable = create_engine(
        sync_url,
        connect_args=connect_args,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        do_run_migrations(connection)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
