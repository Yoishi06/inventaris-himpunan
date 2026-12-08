"""Async SQLAlchemy database setup.

Dual-database support via the DATABASE_URL environment variable:

  * Development lokal (MySQL / Laragon):
      DATABASE_URL=mysql+aiomysql://root:@127.0.0.1:3306/inventory

  * Production (Supabase PostgreSQL via Transaction Pooler):
      DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST:6543/postgres

The async driver and engine options are chosen automatically based on the
dialect prefix of DATABASE_URL. No database credentials are hardcoded.
"""

from collections.abc import AsyncGenerator
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
_database_url = settings.database_url
_parsed = urlparse(_database_url)
_dialect = _parsed.scheme.split("+")[0]  # e.g. "mysql" or "postgresql"

# ---------------------------------------------------------------------------
# Engine options shared by both dialects
# ---------------------------------------------------------------------------
_engine_kwargs: dict = {
    "echo": settings.debug,
    "pool_pre_ping": True,
}

# ---------------------------------------------------------------------------
# Dialect-specific engine options
# ---------------------------------------------------------------------------
if _dialect == "postgresql":
    # asyncpg driver for PostgreSQL
    #
    # Supabase Transaction Pooler (port 6543) multiplexes many connections
    # over a small pool of server-side connections. Prepared statements are
    # scoped to a single server connection, so we MUST disable SQLAlchemy's
    # prepared-statement cache to avoid "cached statement cannot be used"
    # errors when a statement is executed on a different server connection.
    _engine_kwargs["connect_args"] = {
        # Supabase requires TLS/SSL.
        "ssl": "require",
        # Disable prepared-statement caching (required for transaction pooler).
        "statement_cache_size": 0,
    }
    # Asyncpg does not benefit from SQLAlchemy's default pool size in the same
    # way; keep a small, bounded pool suitable for serverless/Vercel.
    _engine_kwargs.setdefault("pool_size", 5)
    _engine_kwargs.setdefault("max_overflow", 10)

# For MySQL (aiomysql) no extra connect_args are needed beyond the defaults.


engine: AsyncEngine = create_async_engine(_database_url, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Create all tables defined on the SQLAlchemy Base metadata.

    This is intended for LOCAL DEVELOPMENT only. Production must use Alembic
    migrations instead, so create_all() is skipped when APP_ENV != "local".
    """
    if settings.app_env != "local":
        return
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def dispose_engine() -> None:
    """Dispose the engine pool.

    Useful in serverless environments (Vercel) to release database connections
    after a request/cold start, preventing idle connections from accumulating.
    """
    await engine.dispose()
