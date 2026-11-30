"""Validate client-captured map images before PDF rendering."""

import base64
import io
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError
from pydantic import Field

from app.ai.envelopes import Contract

MAX_PNG_BYTES = 4 * 1024 * 1024
MAX_ENCODED_CHARS = ((MAX_PNG_BYTES + 2) // 3) * 4


class MapSnapshotInput(Contract):
    """Bounded PNG attachment supplied by the browser."""

    png_base64: str = Field(min_length=1, max_length=MAX_ENCODED_CHARS)
    includes_demo: bool


@dataclass(frozen=True)
class ReportSnapshot:
    """Decoded image with a sanitized byte representation."""

    png: bytes
    includes_demo: bool


def validate_snapshot(snapshot: MapSnapshotInput) -> ReportSnapshot:
    """Accept a single limited PNG frame and remove source image metadata."""

    try:
        raw = base64.b64decode(snapshot.png_base64, validate=True)
    except ValueError as error:
        raise ValueError("Invalid map snapshot encoding") from error
    if len(raw) > MAX_PNG_BYTES:
        raise ValueError("Map snapshot is too large")
    try:
        with Image.open(io.BytesIO(raw), formats=["PNG"]) as image:
            width, height = image.size
            if width > 4096 or height > 4096 or width * height > 8_000_000:
                raise ValueError("Map snapshot dimensions exceed the limit")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Map snapshot must be a single image")
            clean = Image.new("RGB", image.size)
            clean.paste(image.convert("RGB"))
            output = io.BytesIO()
            clean.save(output, format="PNG")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Map snapshot must be a valid PNG") from error
    return ReportSnapshot(png=output.getvalue(), includes_demo=snapshot.includes_demo)
