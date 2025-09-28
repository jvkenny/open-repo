"""First-layer detector interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from auto_arcgis.ingestion import FeatureAnnotation
from auto_arcgis.datasets.schematic import cv2_to_rgb

try:  # pragma: no cover - optional dependency
    import torch
    from torch import nn
    from torchvision.models.detection import fasterrcnn_resnet50_fpn
    from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
except ModuleNotFoundError:  # pragma: no cover - fallback when torch/torchvision absent
    torch = None  # type: ignore[assignment]
    nn = object  # type: ignore[assignment]


@dataclass(slots=True)
class DetectorOutput:
    """Output of the first-layer detector."""

    annotations: list[FeatureAnnotation]
    heatmap: np.ndarray | None = None


class BaseDetector(ABC):
    """Abstract base class for schematic detectors."""

    @abstractmethod
    def infer(self, image: np.ndarray) -> DetectorOutput:
        """Run inference on a schematic image."""


class DummyDetector(BaseDetector):
    """No-op detector used for initial pipeline integration."""

    def infer(self, image: np.ndarray) -> DetectorOutput:  # pragma: no cover - placeholder
        height, width = image.shape[:2]
        center = (width / 2, height / 2)
        placeholder = FeatureAnnotation(name="placeholder", description=None, center=center)
        return DetectorOutput(annotations=[placeholder])


class TorchVisionDetector(BaseDetector):
    """Detector backed by torchvision Faster R-CNN models."""

    def __init__(
        self,
        class_names: Iterable[str],
        *,
        score_threshold: float = 0.5,
        device: str | None = None,
        model: "nn.Module" | None = None,
    ) -> None:
        if torch is None:
            raise RuntimeError(
                "Torch and torchvision are required for TorchVisionDetector. Install the 'gpu' extra."
            )
        self.class_names = list(class_names)
        if not self.class_names:
            raise ValueError("TorchVisionDetector requires at least one class name")
        self.class_to_idx = {name: index + 1 for index, name in enumerate(self.class_names)}
        self.idx_to_class = {index: name for name, index in self.class_to_idx.items()}
        resolved_device = device
        if resolved_device in {None, "auto"}:
            resolved_device = "cuda" if torch.cuda.is_available() else "cpu"  # type: ignore[attr-defined]
        self.device = torch.device(resolved_device)
        self.score_threshold = float(score_threshold)

        if model is None:
            base_model = fasterrcnn_resnet50_fpn(weights=None, weights_backbone=None)
            in_features = base_model.roi_heads.box_predictor.cls_score.in_features
            base_model.roi_heads.box_predictor = FastRCNNPredictor(
                in_features, len(self.class_names) + 1
            )
            self.model = base_model
        else:
            self.model = model

        self.model.to(self.device)
        self.model.eval()

    def infer(self, image: np.ndarray) -> DetectorOutput:
        if torch is None:
            raise RuntimeError("TorchVisionDetector cannot run inference without torch installed")

        tensor = torch.from_numpy(cv2_to_rgb(image).astype(np.float32) / 255.0).permute(2, 0, 1)
        tensor = tensor.to(self.device)

        with torch.no_grad():
            predictions = self.model([tensor])[0]

        boxes = predictions["boxes"].detach().cpu().numpy()
        scores = predictions["scores"].detach().cpu().numpy()
        labels = predictions["labels"].detach().cpu().numpy()

        annotations: list[FeatureAnnotation] = []
        for box, score, label in zip(boxes, scores, labels):
            if score < self.score_threshold:
                continue
            class_name = self.idx_to_class.get(int(label), "unknown")
            x_min, y_min, x_max, y_max = box.tolist()
            center = ((x_min + x_max) / 2, (y_min + y_max) / 2)
            annotations.append(
                FeatureAnnotation(
                    name=f"{class_name}-{len(annotations)}",
                    description=None,
                    center=center,
                    symbol_class=class_name,
                    bounding_box=(x_min, y_min, x_max, y_max),
                    attributes={"score": float(score)},
                )
            )

        return DetectorOutput(annotations=annotations)

    def save(self, path: Path) -> None:
        if torch is None:
            raise RuntimeError("TorchVisionDetector cannot save without torch installed")
        payload = {
            "model_state_dict": self.model.state_dict(),
            "classes": self.class_names,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(payload, path)

    @classmethod
    def from_checkpoint(
        cls,
        checkpoint_path: Path,
        *,
        score_threshold: float = 0.5,
        device: str | None = None,
    ) -> "TorchVisionDetector":
        if torch is None:
            raise RuntimeError("TorchVisionDetector requires torch to load checkpoints")
        checkpoint = torch.load(checkpoint_path, map_location="cpu")
        classes = checkpoint.get("classes")
        if not classes:
            raise ValueError("Checkpoint missing class definitions")
        detector = cls(class_names=classes, score_threshold=score_threshold, device=device)
        detector.model.load_state_dict(checkpoint["model_state_dict"])
        detector.model.to(detector.device)
        detector.model.eval()
        return detector

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> "TorchVisionDetector":
        checkpoint = config.get("checkpoint")
        score_threshold = config.get("score_threshold", 0.5)
        device = config.get("device")
        classes = config.get("classes")
        if checkpoint:
            return cls.from_checkpoint(Path(checkpoint), score_threshold=score_threshold, device=device)
        if not classes:
            raise ValueError("Detector config must define 'classes' when no checkpoint is provided")
        return cls(class_names=classes, score_threshold=score_threshold, device=device)
