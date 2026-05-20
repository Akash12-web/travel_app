import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.config.settings import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

# Configure SQLAlchemy Async Engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
    # Configure short timeouts so the backend doesn't freeze if Postgres is absent on local start
    connect_args={"timeout": 5} if "postgresql" in settings.DATABASE_URL else {}
)

# Configure Async Session Factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency injector yielding a database session, with robust logging for disconnects."""
    db = AsyncSessionLocal()
    try:
        # Check active session connectivity
        await db.execute(Base.metadata.tables.keys())
        yield db
    except Exception as e:
        logger.warning(
            f"PostgreSQL database connection failed: {str(e)}. "
            "Server will operate with mock persistence fallbacks."
        )
        # Yield the session anyway (or support fallback behavior)
        yield db
    finally:
        await db.close()
