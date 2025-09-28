"""Pipeline orchestration for Auto ArcGIS."""

from .detector import BaseDetector, DetectorOutput, DummyDetector, TorchVisionDetector
from .inference import InferencePipeline

__all__ = [
    "BaseDetector",
    "DetectorOutput",
    "DummyDetector",
    "TorchVisionDetector",
    "InferencePipeline",
]
