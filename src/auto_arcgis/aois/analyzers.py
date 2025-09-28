"""Second-layer analyzers with pluggable backends."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Protocol

import cv2
import numpy as np
from PIL import Image

from auto_arcgis.ingestion import FeatureAnnotation

LOGGER = logging.getLogger("auto_arcgis.analyzers")

try:  # pragma: no cover - optional dependency
    import pytesseract
except ModuleNotFoundError:  # pragma: no cover - fallback when pytesseract absent
    pytesseract = None  # type: ignore[assignment]

try:  # pragma: no cover - optional dependency
    import torch
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
except ModuleNotFoundError:  # pragma: no cover - optional
    torch = None  # type: ignore[assignment]
    TrOCRProcessor = None  # type: ignore[assignment]
    VisionEncoderDecoderModel = None  # type: ignore[assignment]


class Analyzer(Protocol):
    """Common protocol for analyzers."""

    def analyze(self, image: np.ndarray, annotation: FeatureAnnotation) -> dict[str, Any]:
        """Return structured analysis for the AOI."""


@dataclass(slots=True)
class SymbolAnalyzer:
    """Template-driven symbol analyzer with fallback heuristics."""

    template_dir: Path | None = None
    match_threshold: float = 0.65
    templates: Dict[str, np.ndarray] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if isinstance(self.template_dir, str):
            self.template_dir = Path(self.template_dir)
        if self.template_dir:
            self._load_templates(self.template_dir)

    def _load_templates(self, directory: Path) -> None:
        directory = directory.expanduser()
        if not directory.exists():
            LOGGER.warning("Template directory %s does not exist", directory)
            return
        for path in directory.glob("*.png"):
            template = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if template is None:
                continue
            self.templates[path.stem] = template
        LOGGER.info("Loaded %s symbol templates", len(self.templates))

    def analyze(self, image: np.ndarray, annotation: FeatureAnnotation) -> dict[str, Any]:
        base_result = {
            "type": annotation.symbol_class or "unknown_symbol",
            "orientation": 0.0,
            "confidence": 0.15,
            "center": list(annotation.center),
        }
        if not self.templates:
            return base_result

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        best_label = None
        best_score = -1.0
        for label, template in self.templates.items():
            if gray.shape[0] < template.shape[0] or gray.shape[1] < template.shape[1]:
                continue
            result = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            if max_val > best_score:
                best_score = float(max_val)
                best_label = label

        if best_label and best_score >= self.match_threshold:
            base_result["type"] = best_label
            base_result["confidence"] = best_score
        else:
            base_result["confidence"] = max(base_result["confidence"], best_score)
        return base_result


@dataclass(slots=True)
class TextAnalyzer:
    """OCR-driven text analyzer with multiple backend options."""

    engine: str = "auto"
    ocr_model: str | None = None
    device: str = "auto"
    min_confidence: float = 0.25
    _processor: Any = field(default=None, init=False)
    _model: Any = field(default=None, init=False)
    _backend: str = field(default="stub", init=False)
    _device: Any = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._backend = self._resolve_backend()
        if self._backend == "trocr":
            self._setup_trocr()

    def _resolve_backend(self) -> str:
        if self.engine != "auto":
            return self.engine
        if self.ocr_model and TrOCRProcessor is not None and torch is not None:
            return "trocr"
        if pytesseract is not None:
            return "pytesseract"
        return "stub"

    def _setup_trocr(self) -> None:
        assert self.ocr_model is not None
        model_path = Path(self.ocr_model)
        if not model_path.exists():
            LOGGER.warning("TrOCR model path %s not found; reverting to stub backend", model_path)
            self._backend = "stub"
            return
        if TrOCRProcessor is None or VisionEncoderDecoderModel is None or torch is None:
            LOGGER.warning("Transformers not available; reverting to stub backend")
            self._backend = "stub"
            return
        self._processor = TrOCRProcessor.from_pretrained(model_path)
        self._model = VisionEncoderDecoderModel.from_pretrained(model_path)
        resolved_device = (
            "cuda" if self.device in {"auto", None} and torch.cuda.is_available() else self.device
        )
        self._device = torch.device(resolved_device or "cpu")
        self._model.to(self._device)
        self._model.eval()

    def analyze(self, image: np.ndarray, annotation: FeatureAnnotation) -> dict[str, Any]:
        if self._backend == "trocr":
            return self._analyze_trocr(image, annotation)
        if self._backend == "pytesseract":
            return self._analyze_pytesseract(image, annotation)
        return {
            "text": annotation.description or annotation.name,
            "confidence": max(self.min_confidence, 0.1),
            "center": list(annotation.center),
        }

    def _analyze_pytesseract(self, image: np.ndarray, annotation: FeatureAnnotation) -> dict[str, Any]:
        if pytesseract is None:
            return {
                "text": annotation.description or annotation.name,
                "confidence": self.min_confidence,
                "center": list(annotation.center),
            }
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        try:
            data = pytesseract.image_to_data(thresh, output_type=pytesseract.Output.DICT)
        except Exception as exc:  # pragma: no cover - depends on external binary
            LOGGER.warning("pytesseract failed: %s", exc)
            return {
                "text": annotation.description or annotation.name,
                "confidence": self.min_confidence,
                "center": list(annotation.center),
            }
        texts = [word for word in data.get("text", []) if word.strip()]
        confs = [int(conf) for conf in data.get("conf", []) if conf.isdigit()]
        text = " ".join(texts).strip() or annotation.description or annotation.name
        confidence = max(self.min_confidence, np.mean(confs) / 100 if confs else self.min_confidence)
        return {
            "text": text,
            "confidence": float(confidence),
            "center": list(annotation.center),
        }

    def _analyze_trocr(self, image: np.ndarray, annotation: FeatureAnnotation) -> dict[str, Any]:
        if self._processor is None or self._model is None or torch is None:
            return {
                "text": annotation.description or annotation.name,
                "confidence": self.min_confidence,
                "center": list(annotation.center),
            }
        pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        inputs = self._processor(images=pil_image, return_tensors="pt")
        pixel_values = inputs.pixel_values.to(self._device)
        with torch.no_grad():
            generated_ids = self._model.generate(pixel_values)
        text = self._processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        return {
            "text": text.strip() or annotation.description or annotation.name,
            "confidence": max(self.min_confidence, 0.5),
            "center": list(annotation.center),
        }


@dataclass(slots=True)
class GeometryAnalyzer:
    """Detect linear features and convert to vector geometry."""

    canny_thresholds: tuple[int, int] = (50, 150)
    hough_threshold: int = 20
    min_line_length: int = 40
    max_line_gap: int = 10
    pixels_per_unit: float | None = None
    confidence_scale: float = 5.0

    def __post_init__(self) -> None:
        self.canny_thresholds = tuple(self.canny_thresholds)
        if len(self.canny_thresholds) != 2:
            raise ValueError("canny_thresholds must contain two integers")

    def analyze(self, image: np.ndarray, annotation: FeatureAnnotation) -> dict[str, Any]:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, self.canny_thresholds[0], self.canny_thresholds[1])
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi / 180,
            threshold=self.hough_threshold,
            minLineLength=self.min_line_length,
            maxLineGap=self.max_line_gap,
        )
        if lines is None or len(lines) == 0:
            bbox = annotation.bounding_box or (
                annotation.center[0] - 10,
                annotation.center[1] - 10,
                annotation.center[0] + 10,
                annotation.center[1] + 10,
            )
            x_min, y_min, x_max, y_max = bbox
            return {
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [float(x_min), float(y_min)],
                        [float(x_max), float(y_max)],
                    ],
                },
                "center": [float((x_min + x_max) / 2), float((y_min + y_max) / 2)],
                "confidence": 0.15,
                "length_pixels": math.hypot(x_max - x_min, y_max - y_min),
            }

        coordinates: list[list[list[float]]] = []
        total_length = 0.0
        max_length = 0.0
        for line in lines:
            x1, y1, x2, y2 = map(float, line[0])
            coords = [[x1, y1], [x2, y2]]
            coordinates.append(coords)
            length = math.hypot(x2 - x1, y2 - y1)
            total_length += length
            max_length = max(max_length, length)

        geometry: dict[str, Any]
        if len(coordinates) == 1:
            geometry = {"type": "LineString", "coordinates": coordinates[0]}
        else:
            geometry = {"type": "MultiLineString", "coordinates": coordinates}

        center_x, center_y = annotation.center
        result = {
            "geometry": geometry,
            "center": [float(center_x), float(center_y)],
            "confidence": min(1.0, len(coordinates) / self.confidence_scale),
            "length_pixels": float(total_length),
        }
        if self.pixels_per_unit:
            result["length_units"] = float(total_length / self.pixels_per_unit)
        return result
