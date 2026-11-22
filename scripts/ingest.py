"""Load the private technical workbook into the configured PostGIS database."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Iterable
from pathlib import Path

# The repository-level CLI must resolve the non-installed API package from a clean checkout.
API_ROOT = Path(__file__).resolve().parents[1] / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

LOGGER = logging.getLogger("ibedc.ingest")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument(
        "--column-map",
        type=Path,
        default=Path("apps/api/app/ingest/column_map.yaml"),
    )
    parser.add_argument("--database-url", default=None)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    """Execute an idempotent ingest and log aggregate reconciliation only."""

    from app.db.session import create_database_engine
    from app.ingest.pipeline import ingest_workbook, result_json

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = _parser().parse_args(argv)
    source_path = args.file.resolve()
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    engine = create_database_engine(args.database_url)
    try:
        result = ingest_workbook(engine, source_path, args.column_map)
    finally:
        engine.dispose()
    LOGGER.info("ingest_complete %s", result_json(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
