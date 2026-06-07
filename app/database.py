from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession
from collections.abc import AsyncGenerator
from app.config import settings

# Create the asynchronous engine for SQLite (via aiosqlite)
async_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,       # SQLModel will print raw SQL queries to your Docker terminal (great for debugging)
    future=True
)

# A function to automatically handle table generation on startup
async def init_db():
    async with async_engine.begin() as conn:
        # This reads our schemas/models and builds the SQLite file tables if they don't exist
        await conn.run_sync(SQLModel.metadata.create_all)

# FastAPI Dependency injection provider for async database sessions
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async_session = sessionmaker(
        async_engine, 
        class_=AsyncSession, 
        expire_on_commit=False
    )
    async with async_session() as session:
        yield session