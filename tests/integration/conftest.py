import os

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://gridpilot:gridpilot@localhost:5433/gridpilot_test"
)


@pytest.fixture(autouse=True)
def stub_event_bus(monkeypatch):
    """These tests exercise DB state transitions, not the SSE fan-out — and
    the cached Redis client (module-level lru_cache) doesn't survive
    pytest-asyncio's per-test event loop. Stub the publish call so tests
    don't need a live Redis connection tied to a specific loop.
    """

    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr("app.services.event_bus.publish_event", _noop)
    monkeypatch.setattr("app.services.health_monitor.publish_event", _noop)
    monkeypatch.setattr("app.services.ingestion.publish_event", _noop)


@pytest_asyncio.fixture
async def db_session():
    import app.models  # noqa: F401 -- import registers every model on Base.metadata
    from app.db import Base

    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()
