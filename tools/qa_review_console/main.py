"""QA Review Console for inspecting inference outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent.parent
EXPORT_DIR = PROJECT_ROOT / "artifacts" / "test_exports"
TEMPLATES = Jinja2Templates(directory=str(APP_DIR / "templates"))


def load_exports() -> list[dict[str, Any]]:
    if not EXPORT_DIR.exists():
        raise FileNotFoundError("artifacts/test_exports directory not found")
    exports: list[dict[str, Any]] = []
    for path in sorted(EXPORT_DIR.glob("*.geojson")):
        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        features = payload.get("features", [])
        summary = {
            "file_name": path.name,
            "feature_count": len(features),
            "categories": {},
            "features": features,
        }
        for feature in features:
            props = feature.get("properties", {})
            category = props.get("category", "unknown")
            summary["categories"].setdefault(category, 0)
            summary["categories"][category] += 1
        exports.append(summary)
    return exports


app = FastAPI(title="QA Review Console", description="GeoJSON inference explorer")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    try:
        exports = load_exports()
    except FileNotFoundError as exc:  # pragma: no cover
        exports = []
        message = str(exc)
    else:
        message = None
    return TEMPLATES.TemplateResponse(
        "index.html",
        {
            "request": request,
            "exports": exports,
            "message": message,
        },
    )


@app.get("/api/exports", response_class=JSONResponse)
async def api_exports() -> JSONResponse:
    return JSONResponse(load_exports())


@app.get("/api/exports/{file_name}", response_class=JSONResponse)
async def api_export_detail(file_name: str) -> JSONResponse:
    for export in load_exports():
        if export["file_name"] == file_name:
            return JSONResponse(export)
    raise HTTPException(status_code=404, detail="Export not found")


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("tools.qa_review_console.main:app", host="0.0.0.0", port=8083, reload=True)
