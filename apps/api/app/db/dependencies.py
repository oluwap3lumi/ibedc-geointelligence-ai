"""FastAPI database dependencies."""

from collections.abc import Iterator

from sqlalchemy.orm import Session, sessionmaker

from app.db.session import create_database_engine


def get_db_session() -> Iterator[Session]:
    """Yield one read transaction for an API request."""

    engine = create_database_engine()
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        with factory() as session:
            yield session
    finally:
        engine.dispose()
