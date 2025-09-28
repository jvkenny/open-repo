from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from auto_arcgis.ingestion import IngestionValidator, load_catalog


def create_sample_image(path: Path) -> None:
    image = np.zeros((512, 512, 3), dtype=np.uint8)
    cv2.rectangle(image, (50, 50), (200, 200), (255, 255, 255), thickness=5)
    cv2.putText(image, "VALVE", (60, 300), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    cv2.imwrite(str(path), image)


def test_catalog_loading_and_validation(tmp_path: Path) -> None:
    image_path = tmp_path / "schematic.png"
    create_sample_image(image_path)

    catalog_payload = [
        {
            "image_path": "schematic.png",
            "drawing_name": "Sample",
            "description": "Test schematic",
            "scale_reference": "1\" = 10'",
            "annotations": [
                {
                    "name": "Valve-A",
                    "description": "Valve symbol",
                    "center": [120, 120],
                    "bounding_box": [80, 80, 160, 160],
                }
            ],
        }
    ]

    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_text(json.dumps(catalog_payload))

    catalog = load_catalog(catalog_path, base_dir=tmp_path)
    assert len(catalog) == 1

    validator = IngestionValidator(catalog)
    issues = validator.run()
    assert not any(issue.level == "error" for issue in issues)
