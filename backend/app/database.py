"""Async SQLAlchemy database setup.

Supports MySQL via aiomysql using the DATABASE_URL environment variable.
Example: mysql+aiomysql://user:password@localhost:3306/inventory
"""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:
    """FastAPI dependency that yields an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Create all tables defined on the SQLAlchemy Base metadata.

    For local development, tables are created on startup. In production,
    use Alembic migrations against your managed MySQL database.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
