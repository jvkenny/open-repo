"""Routing of areas of interest (AOIs) to specialized analyzers."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterable

import cv2
import numpy as np

from auto_arcgis.ingestion import FeatureAnnotation, ImageResolver


class AOITask(Enum):
    SYMBOL = auto()
    TEXT = auto()
    GEOMETRY = auto()


@dataclass(slots=True)
class AOI:
    """Representation of a localized area of a schematic."""

    image: np.ndarray
    annotation: FeatureAnnotation
    task: AOITask


class AOIRouter:
    """Determine which analyzer should process each AOI."""

    def __init__(self, text_keywords: Iterable[str] | None = None) -> None:
        self.text_keywords = {kw.lower() for kw in text_keywords or []}

    def assign(self, annotation: FeatureAnnotation) -> AOITask:
        symbol = (annotation.symbol_class or "").lower()
        name = annotation.name.lower()
        description = (annotation.description or "").lower()

        if any(keyword in description for keyword in self.text_keywords):
            return AOITask.TEXT
        if symbol.startswith("text") or "note" in name:
            return AOITask.TEXT
        if symbol.startswith("pipe") or "line" in name:
            return AOITask.GEOMETRY
        if annotation.bounding_box and self._is_line_like(annotation.bounding_box):
            return AOITask.GEOMETRY
        return AOITask.SYMBOL

    @staticmethod
    def _is_line_like(bbox: tuple[float, float, float, float]) -> bool:
        x_min, y_min, x_max, y_max = bbox
        width = abs(x_max - x_min)
        height = abs(y_max - y_min)
        aspect = max(width, height) / max(min(width, height), 1.0)
        return aspect > 5

    def build_aois(
        self,
        resolver: ImageResolver,
        annotations: Iterable[FeatureAnnotation],
        *,
        padding: int = 32,
        mode: int = cv2.IMREAD_COLOR,
    ) -> list[AOI]:
        aois: list[AOI] = []
        for annotation in annotations:
            task = self.assign(annotation)
            crop = resolver.crop_annotation(annotation, context_padding=padding, mode=mode)
            aois.append(AOI(image=crop, annotation=annotation, task=task))
        return aois
