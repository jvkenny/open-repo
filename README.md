# Auto ArcGIS

Digitize underground plumbing schematics using a multi-stage computer vision pipeline that exports ArcGIS-ready datasets.

## Installation

```bash
poetry install --with dev
# Optional GPU/torchvision support
poetry install --extras gpu
```

Optional tooling:

- Install `pytesseract` and the Tesseract binary for improved OCR (`brew install tesseract` on macOS, `apt install tesseract-ocr` on Ubuntu).
- Provide locally downloaded TrOCR checkpoints if you plan to use the transformer-based OCR backend.

## Training the First-Layer Detector

1. Prepare a catalog JSON (see `dataset/catalog.sample.json`) with bounding boxes for detectable symbols.
2. Adjust detector hyperparameters in `configs/default.yaml` under `model.detector` and `training.detector`.
3. Run the training script:

```bash
python scripts/train_detector.py --catalog dataset/catalog.sample.json --output artifacts/checkpoints/detector.pt
```

The script saves the best validation checkpoint to the requested path and always writes `detector_last.pt` with the final epoch weights.

## Running Inference

```bash
python scripts/run_pipeline.py \
  --config configs/default.yaml \
  --catalog dataset/catalog.sample.json \
  --output artifacts/exports
```

Key configuration knobs (`configs/default.yaml`):

- `model.detector`: choose detector type, checkpoint path, score thresholds, and symbol class list.
- `pipeline.router`: control text keyword hints for AOI routing.
- `pipeline.analyzers.symbol`: configure template directory and match thresholds.
- `pipeline.analyzers.text`: choose OCR backend (`auto`, `pytesseract`, or `trocr`).
- `pipeline.analyzers.geometry`: tweak edge/line detection parameters and scale calibration.

Exports are written as GeoJSON files per schematic, containing symbol, text, and geometry features.


## Tools

- Annotation Studio: `poetry run uvicorn tools.annotation_studio.main:app --reload`
- Dataset Explorer: `poetry run uvicorn tools.dataset_explorer.main:app --reload`
- QA Review Console: `poetry run uvicorn tools.qa_review_console.main:app --reload`

Refer to `ARCHITECTURE.md` for the system design and `PLAN.md` for the implementation roadmap.
