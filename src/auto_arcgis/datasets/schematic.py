"""PyTorch dataset for schematic data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable

import cv2
import numpy as np

try:  # pragma: no cover - optional dependency
    import torch
    from torch.utils.data import DataLoader, Dataset
except ModuleNotFoundError:  # pragma: no cover - fallback when torch absent
    torch = None  # type: ignore[assignment]
    DataLoader = object  # type: ignore[misc,assignment]
    Dataset = object  # type: ignore[misc,assignment]

from ..ingestion import ImageResolver, SchematicRecord


@dataclass(slots=True)
class SchematicDataset(Dataset):
    """Dataset yielding whole schematics with annotations."""

    records: list[SchematicRecord]
    transforms: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    image_mode: int = cv2.IMREAD_COLOR

    def __post_init__(self) -> None:
        if torch is None:
            raise RuntimeError(
                "PyTorch is required for SchematicDataset. Install the 'gpu' extra or add torch manually."
            )

    def __len__(self) -> int:  # pragma: no cover - trivial
        return len(self.records)

    def __getitem__(self, index: int) -> dict[str, Any]:
        record = self.records[index]
        resolver = ImageResolver(record.image_path)
        image = resolver.load(mode=self.image_mode)
        sample = {
            "image": self._to_tensor(image),
            "record": record,
            "annotations": record.annotations,
        }
        if self.transforms:
            sample = self.transforms(sample)
        return sample

    @staticmethod
    def _to_tensor(image: np.ndarray) -> "torch.Tensor":  # type: ignore[name-defined]
        image_rgb = cv2_to_rgb(image)
        array = image_rgb.astype(np.float32) / 255.0
        tensor = torch.from_numpy(array).permute(2, 0, 1)  # type: ignore[operator]
        return tensor


def collate_schematics(batch: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Default collate function that preserves per-record annotations."""

    batch_list = list(batch)
    if not batch_list:
        return {}
    images = torch.stack([item["image"] for item in batch_list])  # type: ignore[index]
    records = [item["record"] for item in batch_list]
    annotations = [item["annotations"] for item in batch_list]
    return {"images": images, "records": records, "annotations": annotations}


def create_dataloader(
    records: list[SchematicRecord],
    *,
    batch_size: int,
    shuffle: bool = True,
    num_workers: int = 0,
    transforms: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
) -> "DataLoader":  # type: ignore[name-defined]
    """Factory that creates a DataLoader for schematic records."""

    dataset = SchematicDataset(records=records, transforms=transforms)
    return DataLoader(  # type: ignore[return-value]
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        collate_fn=collate_schematics,
    )


def cv2_to_rgb(image: np.ndarray) -> np.ndarray:
    """Convert BGR numpy array to RGB."""

    if image.ndim == 2:
        return np.stack([image, image, image], axis=-1)
    return image[..., ::-1]
