#!/usr/bin/env python3
"""Train the first-layer detector using torchvision Faster R-CNN."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any

import numpy as np

from auto_arcgis.config import load_config
from auto_arcgis.datasets import DetectionDataset, build_class_map, detection_collate
from auto_arcgis.ingestion import load_catalog
from auto_arcgis.pipeline import TorchVisionDetector
from auto_arcgis.utils import configure_logging

try:  # pragma: no cover - optional dependency
    import torch
    from torch.utils.data import DataLoader, random_split
except ModuleNotFoundError as exc:  # pragma: no cover - dependency guard
    raise RuntimeError("Torch is required to train the detector") from exc


LOGGER = logging.getLogger("auto_arcgis.detector")


def make_dataloaders(
    dataset: DetectionDataset,
    *,
    batch_size: int,
    num_workers: int,
    val_split: float,
    seed: int = 42,
) -> tuple[DataLoader, DataLoader | None]:
    total = len(dataset)
    if total < 2 or val_split <= 0:
        val_size = 0
    else:
        val_size = max(1, int(round(total * val_split)))
        if val_size >= total:
            val_size = total - 1
    train_size = total - val_size
    generator = torch.Generator().manual_seed(seed)
    if train_size <= 0:
        raise ValueError("Dataset too small for requested validation split")
    train_dataset, val_dataset = random_split(dataset, [train_size, val_size], generator=generator)

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        collate_fn=detection_collate,
    )
    val_loader = None
    if val_size > 0:
        val_loader = DataLoader(
            val_dataset,
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
            collate_fn=detection_collate,
        )

    return train_loader, val_loader


def train_one_epoch(detector: TorchVisionDetector, loader: DataLoader, optimizer: torch.optim.Optimizer) -> float:
    detector.model.train()
    total_loss = 0.0
    batches = 0
    for images, targets in loader:
        images = [img.to(detector.device) for img in images]
        processed_targets: list[dict[str, Any]] = []
        for target in targets:
            processed = {
                key: value.to(detector.device)
                if isinstance(value, torch.Tensor)
                else value
                for key, value in target.items()
                if key not in {"annotations", "record"}
            }
            processed_targets.append(processed)

        optimizer.zero_grad(set_to_none=True)
        loss_dict = detector.model(images, processed_targets)
        losses = sum(loss for loss in loss_dict.values())
        losses.backward()
        optimizer.step()

        total_loss += float(losses.detach().cpu().item())
        batches += 1
    detector.model.eval()
    return total_loss / max(batches, 1)


def evaluate(detector: TorchVisionDetector, loader: DataLoader) -> float:
    detector.model.train()  # Need to be in training mode to get losses
    total_loss = 0.0
    batches = 0
    with torch.no_grad():
        for images, targets in loader:
            if not images:
                continue
            images = [img.to(detector.device) for img in images]
            processed_targets: list[dict[str, Any]] = []
            for target in targets:
                processed = {
                    key: value.to(detector.device)
                    if isinstance(value, torch.Tensor)
                    else value
                    for key, value in target.items()
                    if key not in {"annotations", "record"}
                }
                processed_targets.append(processed)
            loss_dict = detector.model(images, processed_targets)
            losses = sum(loss for loss in loss_dict.values())
            total_loss += float(losses.detach().cpu().item())
            batches += 1
    detector.model.eval()  # Return to eval mode
    return total_loss / max(batches, 1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the Auto ArcGIS detector")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--catalog", type=Path, default=Path("dataset/catalog.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/checkpoints/detector.pt"))
    parser.add_argument("--epochs", type=int, default=None, help="Override number of epochs")
    parser.add_argument("--batch-size", type=int, default=None, help="Override batch size")
    args = parser.parse_args()

    configure_logging()
    config = load_config(args.config)

    detector_cfg = (config.get("model") or {}).get("detector", {})
    training_cfg = (config.get("training") or {}).get("detector", {})

    catalog = load_catalog(args.catalog)
    if not catalog:
        raise ValueError("Catalog is empty – cannot train detector")

    classes = detector_cfg.get("classes")
    if not classes:
        # Fall back to deriving classes from the catalog
        classes = sorted(build_class_map(catalog).keys())
    class_map = {name: idx + 1 for idx, name in enumerate(classes)}

    dataset = DetectionDataset(records=catalog, class_map=class_map)

    epochs = args.epochs or training_cfg.get("epochs", 10)
    batch_size = args.batch_size or training_cfg.get("batch_size", 2)
    num_workers = training_cfg.get("num_workers", 4)
    val_split = float(training_cfg.get("val_split", 0.2))
    learning_rate = float(training_cfg.get("learning_rate", 5e-4))
    weight_decay = float(training_cfg.get("weight_decay", 5e-4))

    train_loader, val_loader = make_dataloaders(
        dataset,
        batch_size=batch_size,
        num_workers=num_workers,
        val_split=val_split,
        seed=config.get("project", {}).get("seed", 42),
    )

    detector = TorchVisionDetector(
        class_names=classes,
        score_threshold=detector_cfg.get("score_threshold", 0.5),
        device=detector_cfg.get("device", "auto"),
    )

    params = [p for p in detector.model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=learning_rate, weight_decay=weight_decay)

    best_val = np.inf
    for epoch in range(1, epochs + 1):
        train_loss = train_one_epoch(detector, train_loader, optimizer)
        val_loss = float("nan")
        if val_loader is not None:
            val_loss = evaluate(detector, val_loader)
        LOGGER.info(
            "Epoch %s/%s - train_loss: %.4f val_loss: %s",
            epoch,
            epochs,
            train_loss,
            f"{val_loss:.4f}" if not np.isnan(val_loss) else "n/a",
        )
        if not np.isnan(val_loss) and val_loss < best_val:
            best_val = val_loss
            detector.save(args.output)
    # Always save final weights and ensure best checkpoint exists if validation was skipped
    if np.isinf(best_val):
        detector.save(args.output)
    detector.save(Path(args.output).with_name("detector_last.pt"))


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    main()
