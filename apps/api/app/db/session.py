"""Database engine and transaction factories."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def create_database_engine(database_url: str | None = None) -> Engine:
    """Create the synchronous SQLAlchemy engine used by ingest and API services."""

    resolved_url = database_url
    if resolved_url is None:
        configured = get_settings().database_url
        if configured is None:
            raise RuntimeError("DATABASE_URL is required for database operations")
        resolved_url = configured.get_secret_value()
    return create_engine(resolved_url, pool_pre_ping=True)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """Yield a transaction-scoped session and always close it."""

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        yield session
