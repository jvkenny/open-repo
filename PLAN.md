# Implementation Plan

## Guiding Outcomes
- Build a reproducible pipeline that transforms annotated plumbing schematics into ArcGIS feature data with traceable provenance.
- Deliver modular code so vision models, heuristics, and GIS exporters can evolve independently.
- Establish feedback loops that incorporate reviewer corrections into continuous training and evaluation.

## Milestone Roadmap
1. **Project Scaffolding & Environment**
   - Set up repository structure, tooling (Poetry/Conda, pre-commit, formatting, linting), and baseline CI checks.
   - Provision experiment tracking (MLflow/W&B) and data versioning (DVC or lightweight alternative).
2. **Dataset Ingestion & Catalog**
   - Implement ingestion scripts validating dictionary inputs, normalizing images, and generating derived annotations.
   - Create `SchematicDataset` and DataLoader wrappers with augmentation configuration.
   - Produce exploratory data analysis notebooks and ingestion QA reports.
3. **First-Layer Schematic Analyzer**
   - Prototype detectors (baseline Faster R-CNN vs DETR/YOLO) using sample + real schematics.
   - Implement evaluation metrics (mAP, recall@IoU), MLflow logging, and architecture configs.
   - Achieve target detection recall/precision on validation set; export checkpoints & model card.
4. **Second-Layer AOI Analyzers**
   - Build AOI router and data structures for cropped detections.
   - Deliver symbol classifier refinements, text detection/OCR stack, and geometry vectorizer with scale calibration.
   - Merge outputs into unified entity graph with confidence scoring.
5. **ArcGIS Export & Validation**
   - Define ArcGIS schema, implement conversion layer using `arcgis`/`arcpy` APIs, and add topology validation checks.
   - Generate sample geodatabases and run integrity reports.
6. **Pipeline Orchestration & Tooling**
   - Stitch components into CLI/batch pipeline supporting end-to-end inference.
   - Add reviewer UI hooks, logging, and monitoring.
   - Prepare deployment packaging, documentation, and user guides.
7. **Tools & Web Applications**
   - Build web-based Schematic Annotation Studio for fast labeling and export to catalog JSON.
   - Develop Dataset Explorer dashboard for inspecting inference outputs and annotation coverage.
   - Ship QA Review Console for human-in-the-loop validation and correction workflows.


## Workstream Details
- **Infrastructure & Tooling**: Repository layout (`src/`, `configs/`, `data/`), configuration management (Hydra/TOML), Docker images with GPU support, CI jobs for lint/tests, integration with MLflow server.
- **Data Engineering**: Annotation validator, preprocessing jobs, augmentation configs, dataset stats, sample weighting, DVC pipelines.
- **Model Development**: Baseline detectors, transfer learning scripts, experiment configs, inference tiling/stitching, metrics dashboards.
- **AOI Analysis Modules**: Symbol refinement classifiers, OCR fine-tuning workflow, geometry extraction utilities, scale detection heuristics, rule-based QA.
- **GIS Integration**: Feature schema definitions, coordinate transforms, export scripts, ArcGIS automated tests.
- **Human-in-the-Loop**: Review tool prototype, correction ingestion, active learning queue, annotation guidelines documentation.
- **Tools & Webapps**: Annotation Studio, QA Review Console, Dataset Explorer/UI kit, deployment packaging for standalone use.

## Dependencies & Sequencing
- Dataset ingestion must precede any model training and AOI routing.
- Scale calibration for geometry extraction depends on reliable legend detection from first-layer outputs.
- ArcGIS export requires stabilized entity graph schema from AOI analyzers.
- Review UI can bootstrap once end-to-end inference produces preliminary outputs.

## Deliverables Per Phase
- Configured repo with CI and reproducible environments.
- Versioned datasets with QA reports and baseline statistics.
- Trained first-layer detector with documented metrics and saved checkpoints.
- AOI analyzer suite with unit/integration tests and confidence calibration curves.
- ArcGIS export module producing validated feature classes, plus CLI for batch conversion.
- Operational docs (READMEs, model cards, user guides) and reviewer tooling.
- Web-based tooling suite (Annotation Studio, Dataset Explorer, QA Review Console) ready for internal use.

## Risk Management
- **Data Scarcity**: Mitigate via augmentation, transfer learning from blueprint datasets, and active learning loops.
- **OCR Accuracy**: Incorporate domain-specific fonts, fallback manual verification, and lexicon-constrained decoding.
- **Scale Detection Errors**: Implement redundancy via user-provided scale metadata and cross-validation with known dimensions.
- **GIS Schema Drift**: Maintain schema contract tests; collaborate with GIS stakeholders for change management.

## Immediate Next Steps
1. Confirm technology stack choices (PyTorch, MLflow, DVC, ArcGIS API availability).
2. Scaffold repository structure and environment automation scripts.
3. Draft ingestion spec and sample annotation dictionaries for validation tests.
