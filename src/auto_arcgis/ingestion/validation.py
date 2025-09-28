"""Validation suite for incoming schematic data."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2

from .schema import Catalog, SchematicRecord


@dataclass(slots=True)
class ValidationIssue:
    """Single validation finding."""

    level: str
    message: str
    record: str | None = None


class IngestionValidator:
    """Validate catalog records and associated assets."""

    def __init__(self, catalog: Catalog, exist_only: bool = False) -> None:
        self.catalog = catalog
        self.exist_only = exist_only
        self.issues: list[ValidationIssue] = []

    def run(self) -> list[ValidationIssue]:
        """Execute validation checks."""

        for record in self.catalog:
            self._validate_record(record)
        return self.issues

    def _validate_record(self, record: SchematicRecord) -> None:
        record_id = record.drawing_name
        if not record.image_path.exists():
            self._add("error", f"Image missing: {record.image_path}", record_id)
            return
        if self.exist_only:
            return
        self._validate_image(record.image_path, record_id)
        self._validate_annotations(record, record_id)

    def _validate_image(self, image_path: Path, record_id: str | None) -> None:
        image = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
        if image is None:
            self._add("error", "Failed to read image", record_id)
            return
        height, width = image.shape[:2]
        if min(height, width) < 256:
            self._add("warning", "Image resolution might be too low for detection", record_id)

    def _validate_annotations(self, record: SchematicRecord, record_id: str | None) -> None:
        if not record.annotations:
            self._add("warning", "Record has no annotations", record_id)
            return
        for index, annotation in enumerate(record.annotations):
            if not annotation.name:
                self._add("warning", f"Annotation {index} missing name", record_id)
            if annotation.center[0] < 0 or annotation.center[1] < 0:
                self._add("error", f"Annotation {index} has negative center coordinates", record_id)
            if annotation.bounding_box:
                if not self._is_valid_box(annotation.bounding_box):
                    self._add("error", f"Annotation {index} has invalid bounding box", record_id)

    @staticmethod
    def _is_valid_box(box: Iterable[float]) -> bool:
        x_min, y_min, x_max, y_max = box
        return x_max > x_min and y_max > y_min

    def _add(self, level: str, message: str, record: str | None) -> None:
        self.issues.append(ValidationIssue(level=level, message=message, record=record))
