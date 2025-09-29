"""Detection Viewer web application for Auto ArcGIS."""

from __future__ import annotations

import io
import json
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image

from auto_arcgis.config import load_config
from auto_arcgis.pipeline import TorchVisionDetector, DummyDetector

APP_DIR = Path(__file__).resolve().parent
TOOLS_DIR = APP_DIR.parent
PROJECT_ROOT = TOOLS_DIR.parent
CONFIG_PATH = PROJECT_ROOT / "configs" / "default.yaml"
TEMPLATES = Jinja2Templates(directory=str(APP_DIR / "templates"))

app = FastAPI(title="Detection Viewer", description="View detection results on schematics")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")

# Global detector instance
detector = None


def initialize_detector() -> None:
    """Initialize the detector from config."""
    global detector
    try:
        config = load_config(CONFIG_PATH)
        detector_cfg = (config.get("model") or {}).get("detector", {})
        
        if detector_cfg.get("checkpoint") and Path(detector_cfg["checkpoint"]).exists():
            detector = TorchVisionDetector.from_checkpoint(
                checkpoint_path=Path(detector_cfg["checkpoint"]),
                score_threshold=detector_cfg.get("score_threshold", 0.5),
                device=detector_cfg.get("device", "auto")
            )
        else:
            # Fall back to creating a new detector with configured classes
            classes = detector_cfg.get("classes", ["gate_valve", "pipe", "text_note"])
            detector = TorchVisionDetector(
                class_names=classes,
                score_threshold=detector_cfg.get("score_threshold", 0.5),
                device=detector_cfg.get("device", "auto")
            )
    except Exception as e:
        print(f"Failed to initialize detector: {e}")
        detector = DummyDetector()


# Initialize on startup
initialize_detector()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """Serve the detection viewer interface."""
    return TEMPLATES.TemplateResponse("index.html", {"request": request})


@app.post("/detect")
async def detect_objects(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(0.5)
) -> JSONResponse:
    """Run detection on uploaded image."""
    global detector
    
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    try:
        # Read and process the image
        image_data = await file.read()
        image = Image.open(io.BytesIO(image_data))
        
        # Convert to RGB if needed
        if image.mode != "RGB":
            image = image.convert("RGB")
        
        # Convert to numpy array
        image_array = np.array(image)
        
        # Update detector threshold if needed
        if hasattr(detector, 'score_threshold'):
            detector.score_threshold = confidence_threshold
        
        # Run detection
        result = detector.infer(image_array)
        
        # Format results for JSON response
        detections = []
        for annotation in result.annotations:
            detection = {
                "name": annotation.name,
                "class": annotation.symbol_class,
                "center": list(annotation.center),
                "confidence": annotation.attributes.get("score", 1.0),
                "description": annotation.description
            }
            
            if annotation.bounding_box:
                x1, y1, x2, y2 = annotation.bounding_box
                detection["bbox"] = {
                    "x1": float(x1),
                    "y1": float(y1), 
                    "x2": float(x2),
                    "y2": float(y2),
                    "width": float(x2 - x1),
                    "height": float(y2 - y1)
                }
            
            detections.append(detection)
        
        return JSONResponse({
            "success": True,
            "detections": detections,
            "image_size": {
                "width": image.width,
                "height": image.height
            },
            "detector_type": type(detector).__name__,
            "total_detections": len(detections)
        })
        
    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e),
            "detector_type": type(detector).__name__
        }, status_code=500)


@app.get("/detector-info")
async def detector_info() -> JSONResponse:
    """Get information about the current detector."""
    global detector
    
    info = {
        "type": type(detector).__name__,
        "classes": getattr(detector, 'class_names', []),
        "score_threshold": getattr(detector, 'score_threshold', 0.5),
        "device": str(getattr(detector, 'device', 'unknown'))
    }
    
    return JSONResponse(info)


@app.post("/update-threshold")
async def update_threshold(threshold: float = Form(...)) -> JSONResponse:
    """Update the detection confidence threshold."""
    global detector
    
    if not (0.0 <= threshold <= 1.0):
        raise HTTPException(status_code=400, detail="Threshold must be between 0.0 and 1.0")
    
    if hasattr(detector, 'score_threshold'):
        detector.score_threshold = threshold
        return JSONResponse({
            "success": True,
            "new_threshold": threshold,
            "detector_type": type(detector).__name__
        })
    else:
        return JSONResponse({
            "success": False,
            "error": "Detector does not support threshold updates",
            "detector_type": type(detector).__name__
        })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8084, reload=True)