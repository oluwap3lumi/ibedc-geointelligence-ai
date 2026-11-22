"""Generate the deterministic, clearly synthetic Phase 1 fixture dataset."""

from __future__ import annotations

import argparse
import csv
from collections.abc import Iterable
from pathlib import Path
from random import Random

import yaml

ROW_COUNT = 300
SEED = 20261030


def _headers(column_map: Path) -> list[str]:
    payload = yaml.safe_load(column_map.read_text(encoding="utf-8"))
    return [column["raw_header"] for column in payload["sheets"][0]["columns"]]


def build_rows(headers: list[str]) -> list[dict[str, object]]:
    """Build synthetic rows with stable known-answer defects."""

    random = Random(SEED)
    states = ("OYO", "OGUN", "KWARA", "OSUN")
    rows: list[dict[str, object]] = []
    for index in range(ROW_COUNT):
        row: dict[str, object] = {header: "N/A" for header in headers}
        state = states[index % len(states)]
        voltage = "11KV/415V" if index % 2 == 0 else "33/0.415"
        row.update(
            {
                "Asset ID": f"SYN-ASSET-{index + 1:04d}",
                "Asset Type": (
                    "Synthetic Distribution Sub Station 11KV_415V"
                    if index % 2 == 0
                    else "Synthetic Distribution Sub Station 33KV_415V"
                ),
                "Latitude": round(6.5 + random.random() * 2, 6),
                "Longtitude": round(3.0 + random.random() * 2, 6),
                "DSS_Parent": "SYNTHETIC-EXTERNAL-REFERENCE",
                "DSS_Owner": f"SYNTHETIC SITE {index % 12 + 1}",
                "DSS_Name": f"SYNTHETIC DSS {index + 1:04d}",
                "DSS_Address": "SYNTHETIC TEST ADDRESS - NOT A REAL ASSET",
                "DSS_Rating": (0.5, 0.3, 0.2, 0.1)[index % 4],
                "DSS_Condition": ("GOOD", "BAD", "NULL")[index % 3],
                "DSS_Voltage_Ratio": voltage,
                "DSS_Fp_with_meter": ("METERED", "UNMETERED", "YES")[index % 3],
                "DSS_MeterNo": "NIL" if index % 3 != 1 else f"SYN-MTR-{index:04d}",
                "DSS_Cus_Profile": ("PUBLIC", "DEDICATED")[index % 2],
                "Bhub_id": f"SYN-H{index % 8 + 1}",
                "Bhub_Name": f"SYNTHETIC HUB {index % 8 + 1}",
                "Region": f"SYNTHETIC REGION {index % 4 + 1}",
                "Status": "IN-ACTIVE" if index % 10 == 0 else "ACTIVE",
                "DSS_Local_Govt": f"SYNTHETIC LGA {index % 10 + 1}",
                "DSS_State": state,
                "DSS_Comment": "SYNTHETIC FIXTURE ONLY",
                "Feeder_Name": f"SYNTHETIC FEEDER {index % 20 + 1}",
                "Feeder_ID": f"SYN-FDR-{index % 20 + 1:02d}",
                "Feeder_Band": ("A20H", "B16H", "C12H", "D8H", "E4H")[index % 5],
            }
        )
        rows.append(row)

    for index in range(5):
        rows[295 + index]["Asset ID"] = rows[index]["Asset ID"]
    for index in range(5):
        rows[280 + index]["Latitude"] = 0
        rows[280 + index]["Longtitude"] = 0
    for index in range(5):
        rows[285 + index]["Latitude"] = 3.5
        rows[285 + index]["Longtitude"] = 7.5
    for index in range(3):
        rows[290 + index]["Asset ID"] = "NIL"
    rows[293]["DSS_Condition"] = "4-WAY FEEDER PILLAR"
    rows[294]["DSS_Voltage_Ratio"] = "INVALID"
    return rows


def write_fixture(column_map: Path, destination: Path) -> None:
    """Write the deterministic fixture using the full approved source schema."""

    headers = _headers(column_map)
    rows = build_rows(headers)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv: Iterable[str] | None = None) -> int:
    """Generate the fixture without reading any private workbook."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--column-map",
        type=Path,
        default=Path("apps/api/app/ingest/column_map.yaml"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/fixtures/dss_synthetic.csv"),
    )
    args = parser.parse_args(argv)
    write_fixture(args.column_map, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
