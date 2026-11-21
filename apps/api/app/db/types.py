"""Database-specific SQLAlchemy types."""

from typing import Any

from sqlalchemy.types import UserDefinedType


class GeometryPoint4326(UserDefinedType[Any]):
    """PostGIS geometry(Point,4326) type without an additional runtime dependency."""

    cache_ok = True

    def get_col_spec(self, **_: object) -> str:
        """Return the exact PostGIS column declaration."""

        return "geometry(Point,4326)"
