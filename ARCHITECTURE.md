# Underground Plumbing Schematic Digitization Architecture

## 1. Vision Pipeline Overview
- **Objective**: Detect and interpret plumbing symbols, annotations, and geometry from historical schematics, producing structured ArcGIS datasets.
- **Approach**: Multi-stage pipeline with a custom trained holistic detector (first layer) feeding specialized analyzers (second layer) to classify, OCR, and vectorize content before GIS export.
- **Core Artefacts**: Harmonized dataset schema, model training scripts, inference service, post-processing engine, and ArcGIS conversion utilities.

## 2. Data Assets & Ingestion
- **Source Catalog**: Folder of annotated schematics where each entry is a dictionary containing `image_path`, `drawing_name`, human-readable `description`, and `feature_center` pixels for known annotations.
- **Storage Layout**: `data/raw/` for original scans, `data/processed/` for normalized tiles and masks, metadata registry (e.g. `dataset/catalog.json`) listing partition, scale, and annotation provenance.
- **Ingestion Pipeline**:
  - Validate schema of incoming dictionaries and resolve image paths.
  - Perform QA checks (resolution, color depth, scale legends present) and log to ingestion report.
  - Normalize orientation, grayscale conversion (optional), scale calibration, and histogram equalization for faded drawings.
  - Generate derived annotation formats (COCO-style bounding boxes, segmentation masks, keypoints) required by detection models.
  - Persist artifacts using versioned identifiers to enable reproducible training runs.

## 3. Dataset Preparation & Augmentation
- **Dataset Abstractions**: Custom `SchematicDataset` class wrapping metadata dictionaries, using PyTorch `Dataset` interface to supply images, annotations, and AOI masks.
- **Splits & Sampling**: Stratified train/val/test split by schematic source; optional k-fold for low-sample symbols; weighting to ensure rare symbol exposure.
- **Augmentation Strategy**: Affine transforms (rotation, scaling, shearing) respecting schematic scale legend; local contrast enhancement; synthetic noise; elastic warping for scans; ensure annotations transformed accordingly.
- **Batching & Data Loaders**: PyTorch `DataLoader` with collate fn to handle variable AOI counts; caching of resized images for faster iteration.

## 4. First-Layer Schematic Analyzer (Holistic Detector)
- **Goal**: Partition full schematics into AOIs and symbol hypotheses, capturing context required for downstream analyzers.
- **Model Choice**: Custom object detector/instance segmentation (e.g. DETR, YOLOX, Mask R-CNN) fine-tuned on plumbing symbol ontology. Consider multi-head outputs for symbol class, AOI bounding boxes, and heatmaps for adjacency.
- **Inputs/Outputs**:
  - Input: Entire schematic image with optional downscaling to GPU-friendly size.
  - Output: Set of detected bounding boxes with class logits, confidence, and AOI grouping ids. For large drawings, optionally produce tiled inference with stitching heuristics.
- **Training Loop**: Standard detection loss (classification, bounding box regression, mask loss) with curriculum learning on symbol complexity. Integrate scale calibration features (predict drawing scale vs legend). Use mixed precision for speed.
- **Evaluation Metrics**: mAP at multiple IoUs, AOI coverage score, recall on rare symbol classes.

## 5. AOI Routing & Task Orchestration
- **AOI Extraction**: Crop and normalize detections; compute contextual margins to retain neighboring labels.
- **Task Router**: Lightweight classifier (rule-based or small CNN) to direct each AOI to the correct second-layer analyzer: `symbol`, `text+link`, or `geometry`.
- **Pipeline Manager**: Orchestrate asynchronous processing using task queue (e.g. asyncio or joblib) to parallelize AOI handling while maintaining dependency order for same schematic.

## 6. Second-Layer Symbol Analyzer
- **Objective**: Refine first-layer detections, classify precise symbol variant, and detect nested elements (e.g. valves with directional arrows).
- **Techniques**:
  - Fine-grained CNN/Transformer classifiers on cropped AOIs.
  - Template matching for highly regular symbols as fallback.
  - Spatial relationship modeling to combine multiple detections into composite components.
- **Outputs**: Normalized symbol type, orientation, connection ports, and confidence scores. Provide geometry anchor points for GIS vectorization.

## 7. Second-Layer Text & Reference Analyzer
- **Objective**: Detect textual annotations associated with plumbing features and link them to relevant symbols or tables.
- **Components**:
  - Text detector (e.g. DBNet, CRAFT) on AOIs flagged as text-heavy.
  - OCR pipeline using transformer-based recognizer (TrOCR) fine-tuned on blueprint fonts.
  - Cross-AOI linking: compare recognized text against description fields in metadata dictionaries; apply string similarity + context windows.
  - Glossary resolver to map shorthand codes to standardized labels.
- **Outputs**: Structured text entries with bounding boxes, resolved meaning, and references to symbol ids.

## 8. Second-Layer Geometry & Measurement Analyzer
- **Objective**: Vectorize linear features (pipes, conduits) and compute real-world dimensions using schematic scale.
- **Workflow**:
  - Preprocess AOIs via edge detection and binarization.
  - Line detection using probabilistic Hough or LSD algorithm; detect junctions via graph-based clustering.
  - Determine scale factor from legend: detect scale text or scale bar using template matching + OCR.
  - Convert pixel distances to real units; smooth geometry with spline fitting; preserve connectivity graph.
- **Outputs**: Polyline/graph representation with associated metadata (diameter from symbol context, slope if available), to feed GIS exporter.

## 9. Data Fusion & Schematic Reconstruction
- **Entity Graph**: Merge outputs into a schematic graph linking symbols, textual descriptors, and geometric primitives.
- **Conflict Resolution**: Use confidence thresholds, spatial heuristics, and human-in-the-loop review queue for ambiguous cases.
- **Global Adjustments**: Align AOIs back to original coordinate system; ensure consistent references to drawing scale and coordinate origin.

## 10. ArcGIS Integration Layer
- **Schema Mapping**: Define feature classes (e.g. `PlumbingSymbols`, `TextAnnotations`, `PipeSegments`) with field definitions aligning to ArcGIS geodatabases.
- **Coordinate System Handling**: Adopt local coordinate system anchored to schematic origin; optional georeferencing to site coordinates if metadata available.
- **Exporters**:
  - Convert internal entity graph to ArcGIS feature sets (using `arcpy` or `arcgis` Python API).
  - Generate geodatabase or feature layer packages with associated attributes.
  - Attach provenance metadata (source file, detection confidences) for QA.
- **Validation**: Run geometry integrity checks, ensure topology rules (no dangling pipes unless flagged), and produce summary reports.

## 11. Training, Evaluation, and Experiment Management
- **Experiment Tracking**: Use MLflow or Weights & Biases for run logging, hyperparameter tracking, and artifact storage (models, metrics, confusion matrices).
- **Continuous Evaluation**: Maintain benchmark suite with representative schematics; execute regression tests after model updates.
- **Active Learning Loop**: Surface low-confidence AOIs for manual annotation to expand dataset iteratively.

## 12. Deployment & Operational Considerations
- **Environment**: Conda/Poetry environment with PyTorch, OpenCV, transformers, ArcGIS SDK dependencies; GPU-enabled training container.
- **Packaging**: CLI entrypoint for batch processing, plus notebook/REST interface for exploratory analysis.
- **Monitoring & Logging**: Structured logs (JSON) capturing pipeline events, AOI outcomes, and performance metrics; integrate with dashboards.
- **Scalability**: Support batched inference on multiple schematics via GPU queue; chunk large drawings to manage memory.

## 13. Human-in-the-Loop & QA Tools
- **Review UI**: Lightweight web or desktop tool for visualizing detections and editing corrections.
- **Feedback Loop**: Export corrected annotations back into dataset catalog, updating training material.

## 14. Security & Compliance
- **Data Handling**: Ensure annotated schematics remain on-prem when required; encrypt at rest.
- **Version Control**: Store code and datasets in Git + DVC or similar for reproducibility.

## 15. Future Enhancements
- Integrate 3D modeling if depth data becomes available.
- Implement transformer-based document layout analysis to improve AOI routing.
- Automate georeferencing using site metadata and control points.
- Extend library to other infrastructure schematics (electrical, HVAC).
