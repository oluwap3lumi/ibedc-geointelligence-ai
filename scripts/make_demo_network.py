"""Generate the isolated, fictional feeder overlay without reading source data."""

import json
from pathlib import Path
from random import Random
from typing import Any

OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "apps"
    / "api"
    / "app"
    / "services"
    / "demo_network.geojson"
)


def build_demo_network() -> dict[str, Any]:
    """Create seeded illustrative lines with no relationship to DSS records."""

    rng = Random(20261129)
    features = []
    for index, (x, y) in enumerate(((3.6, 7.5), (3.7, 6.9), (4.6, 8.6)), start=1):
        junction = [round(x + rng.uniform(0.08, 0.18), 4), round(y + 0.08, 4)]
        for kind, coordinates in (
            ("route", [[x, y], junction, [round(x + 0.25, 4), round(y + 0.12, 4)]]),
            ("connectivity", [junction, [round(x + 0.19, 4), round(y - 0.05, 4)]]),
        ):
            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "LineString", "coordinates": coordinates},
                    "properties": {
                        "is_demo": True,
                        "kind": kind,
                        "label": f"Illustrative feeder {index} {kind}",
                    },
                }
            )
    return {"type": "FeatureCollection", "is_demo": True, "features": features}


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(build_demo_network(), indent=2) + "\n", encoding="utf-8")
