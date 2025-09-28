"""Data models for schematic ingestion."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import json


@dataclass(slots=True)
class FeatureAnnotation:
    """Semantic description of a feature within a schematic."""

    name: str
    description: str | None
    center: tuple[float, float]
    symbol_class: str | None = None
    bounding_box: tuple[float, float, float, float] | None = None
    attributes: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FeatureAnnotation":
        try:
            center_raw = data["center"]
        except KeyError as exc:  # pragma: no cover - defensive
            raise ValueError("Feature annotation missing 'center' field") from exc
        if not isinstance(center_raw, Iterable) or len(center_raw) != 2:
            raise ValueError("Feature annotation 'center' must be a 2-element iterable")
        center = float(center_raw[0]), float(center_raw[1])
        bbox_raw = data.get("bounding_box")
        bounding_box = None
        if bbox_raw is not None:
            if not isinstance(bbox_raw, Iterable) or len(bbox_raw) != 4:
                raise ValueError("'bounding_box' must be a 4-element iterable")
            bounding_box = tuple(float(v) for v in bbox_raw)  # type: ignore[assignment]
        return cls(
            name=str(data.get("name", "")),
            description=data.get("description"),
            center=center,
            symbol_class=data.get("symbol_class"),
            bounding_box=bounding_box,
            attributes={k: v for k, v in data.items() if k not in {"name", "description", "center", "symbol_class", "bounding_box"}},
        )


@dataclass(slots=True)
class SchematicRecord:
    """Annotated schematic entry."""

    image_path: Path
    drawing_name: str
    description: str | None
    scale_reference: str | None
    annotations: list[FeatureAnnotation]
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any], base_dir: Path | None = None) -> "SchematicRecord":
        try:
            image_path_str = data["image_path"]
        except KeyError as exc:  # pragma: no cover - defensive
            raise ValueError("Schematic record missing 'image_path'") from exc
        image_path = Path(image_path_str)
        if base_dir and not image_path.is_absolute():
            image_path = base_dir / image_path
        annotations = [FeatureAnnotation.from_dict(item) for item in data.get("annotations", [])]
        metadata_fields = {
            key: value
            for key, value in data.items()
            if key
            not in {"image_path", "drawing_name", "description", "scale_reference", "annotations"}
        }
        return cls(
            image_path=image_path,
            drawing_name=str(data.get("drawing_name", image_path.stem)),
            description=data.get("description"),
            scale_reference=data.get("scale_reference"),
            annotations=annotations,
            metadata=metadata_fields,
        )


Catalog = list[SchematicRecord]


def load_catalog(path: Path, base_dir: Path | None = None) -> Catalog:
    """Load a dataset catalog from JSON."""

    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError("Catalog JSON must be a list of records")
    return [SchematicRecord.from_dict(item, base_dir=base_dir or path.parent) for item in payload]
