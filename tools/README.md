# Tools Suite

This directory hosts self-contained web applications that support dataset creation, inspection, and review for the Auto ArcGIS project.

## Available Apps

- `annotation_studio`: lightweight labeling interface for generating catalog-ready annotations from raw schematics.
- `dataset_explorer`: dashboard for browsing catalog entries, previewing schematics, and reviewing annotation coverage statistics.
- `qa_review_console`: viewer for inference outputs (GeoJSON) to support quality assurance and correction workflows.

Each application exposes a FastAPI server with a simple HTML/JavaScript front end. Use `poetry run uvicorn tools.<app>.main:app --reload` to launch locally.
