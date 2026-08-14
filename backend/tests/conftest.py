"""Shared pytest configuration and database fixtures."""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import json
import sqlalchemy.dialects.postgresql as pg
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY

class SQLiteCompatibleArray(PG_ARRAY):
    def bind_processor(self, dialect):
        if dialect.name == "sqlite":
            def process(value):
                if value is not None:
                    return json.dumps(value)
                return value
            return process
        return super().bind_processor(dialect)

    def result_processor(self, dialect, coltype):
        if dialect.name == "sqlite":
            def process(value):
                if isinstance(value, str):
                    try:
                        return json.loads(value)
                    except Exception:
                        return []
                return value
            return process
        return super().result_processor(dialect, coltype)

# Patch the ARRAY type
pg.ARRAY = SQLiteCompatibleArray

# Import Base from app.models to ensure all models are registered on Base.metadata
from app.models import Base

from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(element, compiler, **kw):
    return "JSON"

@compiles(ARRAY, "sqlite")
def compile_array_sqlite(element, compiler, **kw):
    return "JSON"

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    policy = asyncio.get_event_loop_policy()
    res = policy.new_event_loop()
    yield res
    res.close()

@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a transactional in-memory SQLite database session for unit tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    
    # Create all tables in the SQLite database
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    AsyncSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False
    )
    
    async with AsyncSessionLocal() as session:
        yield session
        
    await engine.dispose()
