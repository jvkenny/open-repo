#!/usr/bin/env python3
"""Command-line interface for running the Auto ArcGIS pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

from auto_arcgis.aois import AOIRouter, GeometryAnalyzer, SymbolAnalyzer, TextAnalyzer
from auto_arcgis.config import load_config
from auto_arcgis.gis import GeoJsonExporter
from auto_arcgis.ingestion import load_catalog
from auto_arcgis.pipeline import BaseDetector, DummyDetector, InferencePipeline, TorchVisionDetector
from auto_arcgis.utils import configure_logging


def build_detector(detector_cfg: dict | None) -> BaseDetector:
    detector_cfg = detector_cfg or {}
    detector_type = detector_cfg.get("type", "dummy")
    if detector_type.lower() in {"fasterrcnn_resnet50_fpn", "torchvision"}:
        try:
            return TorchVisionDetector.from_config(detector_cfg)
        except Exception as exc:  # pragma: no cover - runtime safeguard
            print(f"[pipeline] Falling back to DummyDetector due to: {exc}")
            return DummyDetector()
    return DummyDetector()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Auto ArcGIS pipeline on schematics")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--catalog", type=Path, default=Path("dataset/catalog.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/exports"))
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    configure_logging()
    config = load_config(args.config)

    catalog = load_catalog(args.catalog)
    detector_cfg = (config.get("model") or {}).get("detector") if isinstance(config.get("model"), dict) else None
    detector = build_detector(detector_cfg)
    pipeline_cfg = config.get("pipeline", {}) if isinstance(config.get("pipeline"), dict) else {}
    analyzers_cfg = pipeline_cfg.get("analyzers", {}) if isinstance(pipeline_cfg.get("analyzers"), dict) else {}

    symbol_cfg = analyzers_cfg.get("symbol", {}) if isinstance(analyzers_cfg.get("symbol"), dict) else {}
    text_cfg = analyzers_cfg.get("text", {}) if isinstance(analyzers_cfg.get("text"), dict) else {}
    geometry_cfg = analyzers_cfg.get("geometry", {}) if isinstance(analyzers_cfg.get("geometry"), dict) else {}

    router_keywords = pipeline_cfg.get("router", {}).get("text_keywords", ["note", "legend", "description"]) if isinstance(pipeline_cfg.get("router", {}), dict) else ["note", "legend", "description"]
    router = AOIRouter(text_keywords=router_keywords)
    symbol_analyzer = SymbolAnalyzer(
        template_dir=Path(symbol_cfg["template_dir"]).expanduser() if symbol_cfg.get("template_dir") else None,
        match_threshold=symbol_cfg.get("match_threshold", 0.65),
    )
    text_analyzer = TextAnalyzer(
        engine=text_cfg.get("engine", "auto"),
        ocr_model=text_cfg.get("ocr_model"),
        device=text_cfg.get("device", "auto"),
        min_confidence=text_cfg.get("min_confidence", 0.25),
    )
    geometry_analyzer = GeometryAnalyzer(
        canny_thresholds=tuple(geometry_cfg.get("canny_thresholds", (50, 150))),
        hough_threshold=geometry_cfg.get("hough_threshold", 20),
        min_line_length=geometry_cfg.get("min_line_length", 40),
        max_line_gap=geometry_cfg.get("max_line_gap", 10),
        pixels_per_unit=geometry_cfg.get("pixels_per_unit"),
        confidence_scale=geometry_cfg.get("confidence_scale", 5.0),
    )
    pipeline = InferencePipeline(
        detector=detector,
        router=router,
        symbol_analyzer=symbol_analyzer,
        text_analyzer=text_analyzer,
        geometry_analyzer=geometry_analyzer,
        exporter=GeoJsonExporter(args.output),
    )

    for record in catalog:
        result = pipeline.run(record)
        summary = result.aggregate()
        print(f"Processed {summary['drawing_name']} -> symbols:{len(summary['symbols'])} "
              f"texts:{len(summary['texts'])} geometry:{len(summary['geometries'])}")


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    main()
