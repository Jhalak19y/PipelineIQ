"""
Database engine and session management.

This module is a direct application of Module 1 concepts:
  - Async/await: the engine and sessions are fully async (asyncpg/aiosqlite)
  - Context managers: get_db_session() is an async context manager that
    guarantees the session is closed and transactions are committed or
    rolled back, even if an exception is raised mid-request.

Without this pattern, a failed request could leave a connection open
or a half-committed transaction sitting in the pool — exactly the kind
of "pipeline failure with no recovery" described in the project brief.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class all ORM models inherit from."""
    pass


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager that yields a database session.

    Commits on success, rolls back on any exception, and always
    closes the session — this is the "Retry / Recovery" pattern
    the project brief calls out as essential for production pipelines.
    """
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency wrapper around get_db_session for route injection."""
    async with get_db_session() as session:
        yield session


async def init_db() -> None:
    """Create all tables. Called once on app startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
