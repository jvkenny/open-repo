from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")

import cv2

from auto_arcgis.datasets import DetectionDataset, build_class_map, detection_collate
from auto_arcgis.ingestion import FeatureAnnotation, SchematicRecord


def make_record(tmp_path: Path) -> SchematicRecord:
    image_path = tmp_path / "schematic.png"
    image = np.zeros((256, 256, 3), dtype=np.uint8)
    cv2.rectangle(image, (50, 60), (150, 160), (255, 255, 255), 1)
    cv2.imwrite(str(image_path), image)

    annotation = FeatureAnnotation(
        name="Valve-A",
        description="",
        center=(100.0, 110.0),
        symbol_class="gate_valve",
        bounding_box=(60.0, 70.0, 140.0, 150.0),
    )
    return SchematicRecord(
        image_path=image_path,
        drawing_name="Sample",
        description="",
        scale_reference=None,
        annotations=[annotation],
    )


def test_detection_dataset_yields_samples(tmp_path: Path) -> None:
    record = make_record(tmp_path)
    class_map = build_class_map([record])
    dataset = DetectionDataset(records=[record], class_map=class_map)

    sample = dataset[0]
    assert sample["image"].shape[-2:] == (256, 256)
    assert sample["target"]["boxes"].shape == (1, 4)
    assert sample["target"]["labels"].tolist() == [1]

    images, targets = detection_collate([sample])
    assert len(images) == 1
    assert len(targets) == 1
    assert targets[0]["boxes"].shape == (1, 4)
