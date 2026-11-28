from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from epicare_api.core.config import Settings


def create_engine(settings: Settings, *, url: str | None = None) -> AsyncEngine:
    return create_async_engine(
        url or settings.database_url.get_secret_value(),
        # ~50 concurrent users; small pool + overflow avoids exhausting
        # Postgres connections when api replicas scale out.
        pool_size=10,
        max_overflow=10,
        # Drop connections that died while idle (DB restarts, NAT timeouts).
        pool_pre_ping=True,
    )


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False: objects stay readable after commit, which async
    # code needs because lazy refreshes would require an implicit await.
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def session_scope(maker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    """Yields a session; rolls back on any exception so a failed request can
    never leave a half-written transaction behind."""
    async with maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """FastAPI dependency. The sessionmaker lives on app.state (created in the
    lifespan) so tests can swap the database without monkeypatching globals."""
    maker: async_sessionmaker[AsyncSession] = request.app.state.sessionmaker
    async for session in session_scope(maker):
        yield session
