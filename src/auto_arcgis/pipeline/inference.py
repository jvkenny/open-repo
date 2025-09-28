"""End-to-end inference orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from auto_arcgis.aois import AOIRouter, AOITask, GeometryAnalyzer, SymbolAnalyzer, TextAnalyzer
from auto_arcgis.ingestion import ImageResolver, SchematicRecord

from .detector import BaseDetector, DetectorOutput


class Exporter(Protocol):
    """Protocol definition for GIS exporters."""

    def export(self, result: "PipelineResult") -> None:  # pragma: no cover - interface
        ...


@dataclass(slots=True)
class PipelineResult:
    """Structured output of the pipeline for a single schematic."""

    record: SchematicRecord
    detector_output: DetectorOutput
    symbol_results: list[dict[str, Any]]
    text_results: list[dict[str, Any]]
    geometry_results: list[dict[str, Any]]

    def aggregate(self) -> dict[str, Any]:
        """Return combined result for downstream consumers."""

        return {
            "drawing_name": self.record.drawing_name,
            "symbols": self.symbol_results,
            "texts": self.text_results,
            "geometries": self.geometry_results,
            "metadata": self.record.metadata,
        }


@dataclass(slots=True)
class InferencePipeline:
    """Coordinate detector, AOI router, analyzers, and exporter."""

    detector: BaseDetector
    router: AOIRouter
    symbol_analyzer: SymbolAnalyzer
    text_analyzer: TextAnalyzer
    geometry_analyzer: GeometryAnalyzer
    exporter: Exporter | None = None

    def run(self, record: SchematicRecord) -> PipelineResult:
        resolver = ImageResolver(record.image_path)
        image = resolver.load()
        detector_output = self.detector.infer(image)
        aois = self.router.build_aois(resolver, detector_output.annotations)

        symbol_results: list[dict[str, Any]] = []
        text_results: list[dict[str, Any]] = []
        geometry_results: list[dict[str, Any]] = []

        for aoi in aois:
            if aoi.task == AOITask.SYMBOL:
                symbol_results.append(self.symbol_analyzer.analyze(aoi.image, aoi.annotation))
            elif aoi.task == AOITask.TEXT:
                text_results.append(self.text_analyzer.analyze(aoi.image, aoi.annotation))
            elif aoi.task == AOITask.GEOMETRY:
                geometry_results.append(self.geometry_analyzer.analyze(aoi.image, aoi.annotation))

        result = PipelineResult(
            record=record,
            detector_output=detector_output,
            symbol_results=symbol_results,
            text_results=text_results,
            geometry_results=geometry_results,
        )
        if self.exporter:
            self.exporter.export(result)
        return result
