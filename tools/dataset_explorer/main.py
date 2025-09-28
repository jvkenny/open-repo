"""Dataset Explorer web application."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent.parent
DATASET_PATH = PROJECT_ROOT / "dataset" / "catalog.json"
TEMPLATES = Jinja2Templates(directory=str(APP_DIR / "templates"))
IMAGE_REGISTRY: dict[str, Path] = {}


def load_catalog() -> list[dict[str, Any]]:
    if not DATASET_PATH.exists():
        raise FileNotFoundError("dataset/catalog.json not found")
    with DATASET_PATH.open("r", encoding="utf-8") as handle:
        catalog = json.load(handle)

    normalized: list[dict[str, Any]] = []
    base_dir = DATASET_PATH.parent
    IMAGE_REGISTRY.clear()
    for entry in catalog:
        img_path = (base_dir / Path(entry.get("image_path", ""))).resolve()
        if not img_path.exists():
            continue
        key = img_path.name
        IMAGE_REGISTRY[key] = img_path
        annotations = entry.get("annotations", [])
        symbol_classes = sorted({(ann.get("symbol_class") or "unlabeled") for ann in annotations})
        normalized.append(
            {
                **entry,
                "image_name": key,
                "image_url": f"/images/{key}",
                "symbol_classes": symbol_classes,
            }
        )
    return normalized


def build_summary(entries: list[dict[str, Any]]) -> dict[str, Any]:
    class_counter: Counter[str] = Counter()
    annotation_total = 0
    for entry in entries:
        annotations = entry.get("annotations", [])
        annotation_total += len(annotations)
        for ann in annotations:
            class_counter.update([ann.get("symbol_class") or "unlabeled"])
    return {
        "schematic_count": len(entries),
        "annotation_total": annotation_total,
        "class_counts": class_counter.most_common(),
    }


app = FastAPI(title="Dataset Explorer", description="Catalog inspection utility")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    try:
        entries = load_catalog()
    except FileNotFoundError as exc:  # pragma: no cover
        entries = []
        summary = None
        message = str(exc)
    else:
        summary = build_summary(entries)
        message = None
    return TEMPLATES.TemplateResponse(
        "index.html",
        {
            "request": request,
            "entries": entries,
            "summary": summary,
            "message": message,
        },
    )


@app.get("/api/catalog", response_class=JSONResponse)
async def catalog_api() -> JSONResponse:
    entries = load_catalog()
    for entry in entries:
        # Drop raw path to avoid leaking filesystem details in API response
        entry.pop("image_path", None)
    return JSONResponse(entries)


@app.get("/images/{image_name}")
async def serve_image(image_name: str) -> FileResponse:
    if not IMAGE_REGISTRY:
        load_catalog()
    path = IMAGE_REGISTRY.get(image_name)
    if path is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("tools.dataset_explorer.main:app", host="0.0.0.0", port=8082, reload=True)
