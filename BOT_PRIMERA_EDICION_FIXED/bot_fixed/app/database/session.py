from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with async_session() as session:
        yield session


def _ensure_schema(sync_conn) -> None:
    """Migración ligera: añade columnas nuevas si no existen."""
    inspector = inspect(sync_conn)
    tables = set(inspector.get_table_names())

    if "users" in tables:
        user_columns = {col["name"] for col in inspector.get_columns("users")}
        migrations = {
            "cooldown_seconds": "ALTER TABLE users ADD COLUMN cooldown_seconds INTEGER DEFAULT 3",
            "last_command_at": "ALTER TABLE users ADD COLUMN last_command_at DATETIME",
            "total_checks": "ALTER TABLE users ADD COLUMN total_checks INTEGER DEFAULT 0",
            "live_checks": "ALTER TABLE users ADD COLUMN live_checks INTEGER DEFAULT 0",
            "dead_checks": "ALTER TABLE users ADD COLUMN dead_checks INTEGER DEFAULT 0",
        }
        for col_name, sql in migrations.items():
            if col_name not in user_columns:
                sync_conn.exec_driver_sql(sql)


async def init_db() -> None:
    from app.database.models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_ensure_schema)
