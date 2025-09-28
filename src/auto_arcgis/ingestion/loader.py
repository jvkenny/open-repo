"""Utilities for loading schematic imagery."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np

from .schema import FeatureAnnotation


@dataclass(slots=True)
class ImageResolver:
    """Load and crop schematic imagery for downstream tasks."""

    image_path: Path
    image: np.ndarray | None = None

    def load(self, mode: int = cv2.IMREAD_COLOR) -> np.ndarray:
        if self.image is None:
            self.image = cv2.imread(str(self.image_path), mode)
        if self.image is None:
            raise FileNotFoundError(f"Could not read image at {self.image_path}")
        return self.image

    def crop_annotation(
        self,
        annotation: FeatureAnnotation,
        context_padding: int = 32,
        mode: int = cv2.IMREAD_COLOR,
    ) -> np.ndarray:
        image = self.load(mode=mode)
        height, width = image.shape[:2]
        if annotation.bounding_box:
            x_min, y_min, x_max, y_max = annotation.bounding_box
        else:
            x_center, y_center = annotation.center
            half = context_padding
            x_min, y_min = x_center - half, y_center - half
            x_max, y_max = x_center + half, y_center + half
        x_min = max(int(x_min) - context_padding, 0)
        y_min = max(int(y_min) - context_padding, 0)
        x_max = min(int(x_max) + context_padding, width)
        y_max = min(int(y_max) + context_padding, height)
        return image[y_min:y_max, x_min:x_max]

    def tile(
        self,
        tile_size: tuple[int, int],
        overlap: float = 0.1,
        mode: int = cv2.IMREAD_COLOR,
    ) -> Iterable[tuple[tuple[int, int], np.ndarray]]:
        image = self.load(mode=mode)
        tile_h, tile_w = tile_size
        step_h = int(tile_h * (1 - overlap))
        step_w = int(tile_w * (1 - overlap))
        for y in range(0, max(image.shape[0] - tile_h + 1, 1), max(step_h, 1)):
            for x in range(0, max(image.shape[1] - tile_w + 1, 1), max(step_w, 1)):
                tile = image[y : y + tile_h, x : x + tile_w]
                yield (x, y), tile
