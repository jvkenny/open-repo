from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from auto_arcgis.aois import GeometryAnalyzer, SymbolAnalyzer, TextAnalyzer
from auto_arcgis.ingestion import FeatureAnnotation


def create_line_image(tmp_path: Path) -> np.ndarray:
    image = np.zeros((128, 128, 3), dtype=np.uint8)
    cv2.line(image, (10, 64), (118, 64), (255, 255, 255), 2)
    cv2.imwrite(str(tmp_path / "line.png"), image)
    return image


def test_symbol_analyzer_without_templates_returns_metadata() -> None:
    analyzer = SymbolAnalyzer()
    annotation = FeatureAnnotation(name="Valve", description=None, center=(50.0, 50.0), symbol_class="valve")
    result = analyzer.analyze(np.zeros((32, 32, 3), dtype=np.uint8), annotation)
    assert result["type"] == "valve"
    assert result["center"] == [50.0, 50.0]


def test_geometry_analyzer_detects_line(tmp_path: Path) -> None:
    analyzer = GeometryAnalyzer()
    annotation = FeatureAnnotation(name="Pipe", description=None, center=(64.0, 64.0), symbol_class="pipe")
    image = create_line_image(tmp_path)
    result = analyzer.analyze(image, annotation)
    assert result["geometry"]["type"] in {"LineString", "MultiLineString"}
    assert result["confidence"] > 0.1


def test_text_analyzer_stub_backend_returns_description() -> None:
    analyzer = TextAnalyzer(engine="stub")
    annotation = FeatureAnnotation(name="Note", description="Sample text", center=(10.0, 10.0))
    result = analyzer.analyze(np.zeros((16, 16, 3), dtype=np.uint8), annotation)
    assert result["text"] == "Sample text"
    assert result["confidence"] >= analyzer.min_confidence
