"""GIS export utilities."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from auto_arcgis.pipeline.inference import PipelineResult


@dataclass(slots=True)
class GeoJsonExporter:
    """Export pipeline results to GeoJSON for early validation."""

    output_dir: Path

    def __post_init__(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(self, result: PipelineResult) -> None:
        feature_collection = {
            "type": "FeatureCollection",
            "name": result.record.drawing_name,
            "features": [],
        }

        for symbol in result.symbol_results:
            feature_collection["features"].append(
                self._build_feature(symbol, "symbol", symbol.get("confidence", 0.0))
            )
        for text in result.text_results:
            feature_collection["features"].append(
                self._build_feature(text, "text", text.get("confidence", 0.0))
            )
        for geometry in result.geometry_results:
            feature_collection["features"].append(
                self._build_feature(geometry, "geometry", geometry.get("confidence", 0.0))
            )

        output_path = self.output_dir / f"{result.record.drawing_name}.geojson"
        with output_path.open("w", encoding="utf-8") as handle:
            json.dump(feature_collection, handle, indent=2)

    @staticmethod
    def _build_feature(payload: dict[str, Any], category: str, confidence: float) -> dict[str, Any]:
        geometry = payload.get("geometry") or {
            "type": "Point",
            "coordinates": payload.get("center", [0.0, 0.0]),
        }
        properties = {
            key: value
            for key, value in payload.items()
            if key not in {"geometry", "center"}
        }
        properties["category"] = category
        properties["confidence"] = confidence
        return {
            "type": "Feature",
            "geometry": geometry,
            "properties": properties,
        }
