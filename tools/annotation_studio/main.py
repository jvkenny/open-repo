"""Annotation Studio web application for Auto ArcGIS."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

APP_DIR = Path(__file__).resolve().parent
TOOLS_DIR = APP_DIR.parent
PROJECT_ROOT = TOOLS_DIR.parent
DATASET_PATH = PROJECT_ROOT / "dataset" / "catalog.json"
TEMPLATES = Jinja2Templates(directory=str(APP_DIR / "templates"))

IMAGE_REGISTRY: dict[str, Path] = {}


class AnnotationPayload(BaseModel):
    name: str
    description: str | None = None
    center: list[float]
    symbol_class: str | None = None
    bounding_box: list[float] | None = None


class SavePayload(BaseModel):
    drawing_name: str
    annotations: list[AnnotationPayload]


def read_catalog_raw() -> list[dict[str, Any]]:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            "dataset/catalog.json not found. Generate sample data or provide a catalog file."
        )
    with DATASET_PATH.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Catalog JSON must be a list of records.")
    validated: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Catalog entries must be objects.")
        validated.append(item)
    return validated


def write_catalog_raw(entries: list[dict[str, Any]]) -> None:
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DATASET_PATH.open("w", encoding="utf-8") as handle:
        json.dump(entries, handle, indent=2)


def load_catalog() -> list[dict[str, Any]]:
    catalog = read_catalog_raw()

    normalized: list[dict[str, Any]] = []
    base_dir = DATASET_PATH.parent  # This is the dataset/ directory
    IMAGE_REGISTRY.clear()
    
    for entry in catalog:
        raw_path_str = entry.get("image_path", "")
        if not raw_path_str:
            # No image path specified
            record = dict(entry)
            record["image_name"] = entry.get("drawing_name", "unknown")
            record["image_url"] = None
            record["image_missing"] = True
            normalized.append(record)
            continue
            
        raw_path = Path(raw_path_str)
        
        # Try different resolution strategies
        resolved = None
        
        # Strategy 1: Relative to dataset directory (current logic)
        candidate1 = (base_dir / raw_path).resolve()
        if candidate1.exists():
            resolved = candidate1
        else:
            # Strategy 2: Relative to project root
            candidate2 = (PROJECT_ROOT / raw_path).resolve()
            if candidate2.exists():
                resolved = candidate2
            else:
                # Strategy 3: Absolute path
                candidate3 = Path(raw_path_str).resolve()
                if candidate3.exists():
                    resolved = candidate3
                else:
                    # Strategy 4: Try removing leading ../ components and resolve from project root
                    clean_path = raw_path_str.lstrip("./")
                    while clean_path.startswith("../"):
                        clean_path = clean_path[3:]
                    candidate4 = (PROJECT_ROOT / clean_path).resolve()
                    if candidate4.exists():
                        resolved = candidate4
        
        record = dict(entry)
        if resolved and resolved.exists():
            key = resolved.name
            IMAGE_REGISTRY[key] = resolved
            record["image_name"] = key
            record["image_url"] = f"/images/{key}"
            record["image_missing"] = False
        else:
            record["image_name"] = raw_path.name or entry.get("drawing_name", "unknown")
            record["image_url"] = None
            record["image_missing"] = True
            # Log the issue for debugging
            print(f"Warning: Could not find image for {entry.get('drawing_name', 'unknown')}: {raw_path_str}")
            print(f"  Tried paths:")
            print(f"    - {candidate1}")
            if 'candidate2' in locals():
                print(f"    - {candidate2}")
            if 'candidate3' in locals():
                print(f"    - {candidate3}")
            if 'candidate4' in locals():
                print(f"    - {candidate4}")
                
        normalized.append(record)
    return normalized


app = FastAPI(title="Annotation Studio", description="Rapid schematic annotation interface")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    try:
        catalog = load_catalog()
    except (FileNotFoundError, ValueError) as exc:  # pragma: no cover - runtime guard
        catalog = []
        message = str(exc)
    else:
        message = None
    return TEMPLATES.TemplateResponse(
        "index.html",
        {
            "request": request,
            "catalog": catalog,
            "message": message,
        },
    )


@app.get("/api/catalog", response_class=JSONResponse)
async def catalog_api() -> JSONResponse:
    try:
        data = load_catalog()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return JSONResponse(data)


@app.post("/api/catalog/save")
async def save_catalog(payload: SavePayload = Body(...)) -> JSONResponse:
    try:
        entries = read_catalog_raw()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    for entry in entries:
        if entry.get("drawing_name") == payload.drawing_name:
            entry["annotations"] = [ann.dict() for ann in payload.annotations]
            write_catalog_raw(entries)
            return JSONResponse({"status": "ok"})
    raise HTTPException(status_code=404, detail="Drawing not found in catalog")


@app.get("/images/{image_name}")
async def serve_image(image_name: str) -> FileResponse:
    if not IMAGE_REGISTRY:
        load_catalog()
    path = IMAGE_REGISTRY.get(image_name)
    if path is None or not path.exists():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


if __name__ == "__main__":  # pragma: no cover - manual launch helper
    import uvicorn

    uvicorn.run("tools.annotation_studio.main:app", host="0.0.0.0", port=8081, reload=True)
