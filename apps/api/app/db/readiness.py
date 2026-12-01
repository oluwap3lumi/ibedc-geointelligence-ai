"""Check that the runtime database has the schema this API expects."""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError


class DatabaseReadiness:
    """Use a bounded connection and require the packaged migration heads."""

    def __init__(self, database_url: str) -> None:
        migrations = Config()
        migrations.set_main_option("script_location", str(Path(__file__).with_name("migrations")))
        self.heads = frozenset(ScriptDirectory.from_config(migrations).get_heads())
        self.engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=1,
            max_overflow=0,
            pool_timeout=2,
            connect_args={"connect_timeout": 2, "options": "-c statement_timeout=1500"},
        )

    def check(self) -> bool:
        """Verify connectivity, PostGIS and the expected schema revision."""
        try:
            with self.engine.connect() as connection:
                heads = frozenset(
                    connection.scalars(text("SELECT version_num FROM public.alembic_version"))
                )
                postgis = connection.scalar(
                    text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis')")
                )
                return bool(self.heads) and heads == self.heads and postgis is True
        except SQLAlchemyError:
            return False
