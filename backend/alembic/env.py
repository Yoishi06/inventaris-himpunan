"""Alembic environment configuration for HMTI Inventory.

Supports both MySQL (aiomysql) and PostgreSQL (asyncpg) via DATABASE_URL.
The PostgreSQL config mirrors backend/app/database.py: SSL required and
prepared-statement cache disabled for Supabase Transaction Pooler.
"""

import asyncio
from logging.config import fileConfig
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import pool

from alembic import context

from app.config import get_settings
from app.database import Base

# Import all models so they are registered on Base.metadata
# (required for Alembic autogenerate to detect tables/columns).
import app.models  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target metadata for autogenerate support.
target_metadata = Base.metadata

settings = get_settings()
_database_url = settings.database_url
_parsed = urlparse(_database_url)
_dialect = _parsed.scheme.split("+")[0]


def _build_async_engine_kwargs() -> dict:
    """Build create_async_engine kwargs mirroring database.py."""
    kwargs: dict = {
        "echo": settings.debug,
        "pool_pre_ping": True,
    }
    if _dialect == "postgresql":
        kwargs["connect_args"] = {
            "ssl": "require",
            "statement_cache_size": 0,
        }
        kwargs.setdefault("pool_size", 5)
        kwargs.setdefault("max_overflow", 10)
    return kwargs


def do_migrations(connection):
    """Run migrations using a sync connection (run inside run_sync)."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode with an async engine."""
    connectable = create_async_engine(_database_url, **_build_async_engine_kwargs())
    async with connectable.connect() as connection:
        await connection.run_sync(do_migrations)
    await connectable.dispose()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (no DBAPI needed)."""
    context.configure(
        url=_database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
