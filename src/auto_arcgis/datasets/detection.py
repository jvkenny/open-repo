"""Datasets for object detection training."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable

import cv2
import numpy as np

from auto_arcgis.ingestion import FeatureAnnotation, ImageResolver, SchematicRecord

try:  # pragma: no cover - optional dependency
    import torch
    from torch.utils.data import Dataset
except ModuleNotFoundError:  # pragma: no cover - fallback when torch absent
    torch = None  # type: ignore[assignment]
    Dataset = object  # type: ignore[misc,assignment]

from .schematic import cv2_to_rgb


def build_class_map(records: Iterable[SchematicRecord], minimum_count: int = 1) -> dict[str, int]:
    """Build a class-to-index mapping from schematic records."""

    class_counts: dict[str, int] = {}
    for record in records:
        for annotation in record.annotations:
            if annotation.bounding_box is None:
                continue
            symbol = annotation.symbol_class or "unknown"
            class_counts[symbol] = class_counts.get(symbol, 0) + 1
    classes = [name for name, count in class_counts.items() if count >= minimum_count]
    classes.sort()
    return {name: index + 1 for index, name in enumerate(classes)}


@dataclass(slots=True)
class DetectionDataset(Dataset):
    """Dataset that yields samples for object detection models."""

    records: list[SchematicRecord]
    class_map: dict[str, int]
    transforms: Callable[[np.ndarray, dict[str, Any]], tuple[np.ndarray, dict[str, Any]]] | None = None
    image_mode: int = cv2.IMREAD_COLOR

    def __post_init__(self) -> None:
        if torch is None:
            raise RuntimeError(
                "PyTorch is required for DetectionDataset. Install the 'gpu' extra or add torch manually."
            )
        self._idx_to_class = {idx: name for name, idx in self.class_map.items()}

    @property
    def idx_to_class(self) -> dict[int, str]:  # pragma: no cover - access helper
        return self._idx_to_class

    def __len__(self) -> int:  # pragma: no cover - trivial
        return len(self.records)

    def __getitem__(self, index: int) -> dict[str, Any]:
        record = self.records[index]
        resolver = ImageResolver(record.image_path)
        image = resolver.load(mode=self.image_mode)
        image_rgb = cv2_to_rgb(image)
        tensor = torch.from_numpy(image_rgb.astype(np.float32) / 255.0).permute(2, 0, 1)  # type: ignore[operator]

        boxes: list[list[float]] = []
        labels: list[int] = []
        areas: list[float] = []
        kept_annotations: list[FeatureAnnotation] = []

        for annotation in record.annotations:
            if annotation.bounding_box is None:
                continue
            symbol = annotation.symbol_class or "unknown"
            if symbol not in self.class_map:
                continue
            x_min, y_min, x_max, y_max = annotation.bounding_box
            boxes.append([float(x_min), float(y_min), float(x_max), float(y_max)])
            labels.append(self.class_map[symbol])
            areas.append(max((x_max - x_min) * (y_max - y_min), 1.0))
            kept_annotations.append(annotation)

        boxes_tensor = torch.tensor(boxes, dtype=torch.float32) if boxes else torch.zeros((0, 4), dtype=torch.float32)
        labels_tensor = torch.tensor(labels, dtype=torch.int64) if labels else torch.zeros((0,), dtype=torch.int64)
        area_tensor = torch.tensor(areas, dtype=torch.float32) if areas else torch.zeros((0,), dtype=torch.float32)
        target = {
            "boxes": boxes_tensor,
            "labels": labels_tensor,
            "image_id": torch.tensor([index], dtype=torch.int64),
            "area": area_tensor,
            "iscrowd": torch.zeros(len(boxes), dtype=torch.int64),
            "annotations": kept_annotations,
            "record": record,
        }

        if self.transforms:
            image_np = tensor.permute(1, 2, 0).numpy()
            image_np, target = self.transforms(image_np, target)
            tensor = torch.from_numpy(image_np).permute(2, 0, 1)

        return {"image": tensor, "target": target}


def detection_collate(batch: Iterable[dict[str, Any]]) -> tuple[list["torch.Tensor"], list[dict[str, Any]]]:
    """Collate function producing lists of tensors and targets."""

    batch_list = list(batch)
    images = [item["image"] for item in batch_list]
    targets = [item["target"] for item in batch_list]
    return images, targets
