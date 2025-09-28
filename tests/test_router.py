from pathlib import Path

import cv2
import numpy as np

from auto_arcgis.aois import AOIRouter, AOITask
from auto_arcgis.ingestion import FeatureAnnotation, ImageResolver


def test_router_assigns_tasks(tmp_path: Path) -> None:
    image_path = tmp_path / "schematic.png"
    image = np.zeros((256, 256, 3), dtype=np.uint8)
    cv2.imwrite(str(image_path), image)

    router = AOIRouter(text_keywords={"legend"})

    resolver = ImageResolver(image_path)
    annotations = [
        FeatureAnnotation(name="Valve-A", description="", center=(128, 128), symbol_class="valve"),
        FeatureAnnotation(name="Note-1", description="Legend entry", center=(64, 64), symbol_class="text"),
        FeatureAnnotation(name="Pipe-1", description="Main line", center=(32, 32), symbol_class="pipe"),
    ]

    aois = router.build_aois(resolver, annotations, padding=0)
    tasks = [aoi.task for aoi in aois]

    assert tasks[0] == AOITask.SYMBOL
    assert tasks[1] == AOITask.TEXT
    assert tasks[2] == AOITask.GEOMETRY
