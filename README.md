# Auto ArcGIS

Digitize underground plumbing schematics using a multi-stage computer vision pipeline that exports ArcGIS-ready datasets.

## Quick Start

### Fresh Ubuntu 24.04 WSL Setup

For a completely fresh Ubuntu 24.04 WSL environment, use the automated setup script:

```bash
# Clone the repository
git clone <repository-url>
cd auto-arcgis

# Run the complete environment setup (installs Python, Poetry, system dependencies, etc.)
./setup_env.sh

# After setup completes, restart your shell or run:
source ~/.bashrc

# Install Python dependencies
poetry install --with dev
```

### Existing Environment

If you already have Python 3.10+ and Poetry installed:

```bash
poetry install --with dev
# Optional GPU/torchvision support
poetry install --extras gpu
# Optional ArcGIS integration
poetry install --extras arcgis
```

### System Dependencies

The setup script automatically installs these, but for manual installation:

- **Ubuntu/Debian**: `apt install tesseract-ocr libopencv-dev python3-dev build-essential`
- **macOS**: `brew install tesseract opencv python@3.11`
- Provide locally downloaded TrOCR checkpoints if you plan to use the transformer-based OCR backend.

## Getting Started

### 1. Generate Sample Data

```bash
poetry run python scripts/generate_sample_data.py
```

This creates sample schematics and a basic catalog for testing the tools.

### 2. Launch Annotation Studio

```bash
make tool-annotator
# or use the short alias: make a
# or manually: poetry run uvicorn tools.annotation_studio.main:app --host 0.0.0.0 --port 8081 --reload
```

Open `http://localhost:8081` to start annotating schematics with an intuitive drag-and-drop interface.

## Training the First-Layer Detector

1. Prepare a catalog JSON (see `dataset/catalog.sample.json`) with bounding boxes for detectable symbols.
2. Adjust detector hyperparameters in `configs/default.yaml` under `model.detector` and `training.detector`.
3. Train the detector:

### Using Makefile (Recommended)

```bash
# Basic training with default settings
make train-detector

# Training with custom parameters
make train-detector EPOCHS=50 BATCH_SIZE=4

# Training with custom paths and settings
make train-detector CONFIG=my_config.yaml CATALOG=my_catalog.json OUTPUT=my_model.pt EPOCHS=20

# Use the short alias
make train EPOCHS=10
```

Available training parameters:
- `CONFIG` - Configuration file path (default: `configs/default.yaml`)
- `CATALOG` - Dataset catalog path (default: `dataset/catalog.json`)
- `OUTPUT` - Output checkpoint path (default: `artifacts/checkpoints/detector.pt`)
- `EPOCHS` - Number of training epochs
- `BATCH_SIZE` - Training batch size

### Manual Command

```bash
poetry run python scripts/train_detector.py --catalog dataset/catalog.json --output artifacts/checkpoints/detector.pt
```

The script saves the best validation checkpoint to the requested path and always writes `detector_last.pt` with the final epoch weights.

## Running Inference

```bash
poetry run python scripts/run_pipeline.py \
  --config configs/default.yaml \
  --catalog dataset/catalog.json \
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

The project includes three web-based tools for dataset creation, exploration, and quality assurance:

### Quick Launch with Makefile

```bash
# Launch individual tools
make tool-annotator     # Annotation Studio (port 8081)
make tool-data-explorer # Dataset Explorer (port 8082) 
make tool-qa-reviewer   # QA Review Console (port 8083)

# Short aliases
make a                  # Annotation Studio (short for tool-annotator)
make qa                 # QA Review Console (short for tool-qa-reviewer)
make de                 # Dataset Explorer (short for tool-data-explorer)

# Launch all tools simultaneously
make all-tools

# Train the detector
make train-detector     # Train with default settings
make train EPOCHS=10    # Train with custom epochs

# View all available targets and options
make help
```

### Manual Launch

```bash
# Annotation Studio - Create and edit annotations
poetry run uvicorn tools.annotation_studio.main:app --host 0.0.0.0 --port 8081 --reload

# Dataset Explorer - Browse catalog and statistics
poetry run uvicorn tools.dataset_explorer.main:app --host 0.0.0.0 --port 8082 --reload

# QA Review Console - Review inference outputs
poetry run uvicorn tools.qa_review_console.main:app --host 0.0.0.0 --port 8083 --reload
```

### Tool Descriptions

- **Annotation Studio** (`http://localhost:8081`): Lightweight labeling interface for generating catalog-ready annotations from raw schematics. Features draggable UI panels and real-time annotation preview.

- **Dataset Explorer** (`http://localhost:8082`): Dashboard for browsing catalog entries, previewing schematics, and reviewing annotation coverage statistics.

- **QA Review Console** (`http://localhost:8083`): Viewer for inference outputs (GeoJSON) to support quality assurance and correction workflows.

## Documentation

- `ARCHITECTURE.md` - System design and component overview
- `PLAN.md` - Implementation roadmap and development phases
- `~/auto_arcgis_setup_guide.md` - Detailed setup guide (created by `setup_env.sh`)

## Troubleshooting

### Common Issues

- **Poetry not found**: Restart your shell or run `source ~/.bashrc` after running the setup script
- **Permission errors**: Ensure your user has proper permissions or use the setup script which handles this
- **Missing system dependencies**: Run `./setup_env.sh` to install all required system packages
- **Tools not loading**: Check that the required ports (8081-8083) are not in use by other applications

### WSL-Specific Notes

- The setup script is optimized for Ubuntu 24.04 in WSL
- For GUI applications, you may need to install an X server
- Docker usage may require logging out and back in after setup
