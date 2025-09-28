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
        return json.load(handle)


def write_catalog_raw(entries: list[dict[str, Any]]) -> None:
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DATASET_PATH.open("w", encoding="utf-8") as handle:
        json.dump(entries, handle, indent=2)


def load_catalog() -> list[dict[str, Any]]:
    catalog = read_catalog_raw()

    normalized: list[dict[str, Any]] = []
    base_dir = DATASET_PATH.parent
    IMAGE_REGISTRY.clear()
    for entry in catalog:
        raw_path = Path(entry.get("image_path", ""))
        resolved = (base_dir / raw_path).resolve()
        if not resolved.exists():
            # Skip entries pointing to missing assets
            continue
        key = resolved.name
        IMAGE_REGISTRY[key] = resolved
        normalized.append(
            {
                **entry,
                "image_name": key,
                "image_url": f"/images/{key}",
            }
        )
    return normalized


app = FastAPI(title="Annotation Studio", description="Rapid schematic annotation interface")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    try:
        catalog = load_catalog()
    except FileNotFoundError as exc:  # pragma: no cover - runtime guard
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
    return JSONResponse(load_catalog())


@app.post("/api/catalog/save")
async def save_catalog(payload: SavePayload = Body(...)) -> JSONResponse:
    entries = read_catalog_raw()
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
