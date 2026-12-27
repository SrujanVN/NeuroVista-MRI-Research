from pathlib import Path
from io import BytesIO
from threading import Lock
from uuid import uuid4, UUID
import base64
import json

import torch
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from starlette.concurrency import run_in_threadpool
from PIL import Image, UnidentifiedImageError

from model import MRIClassifier, MODEL_NAMES, predict
from reports import make_report, make_comparison_report

ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT / "weights"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)
MAX_BYTES = 12 * 1024 * 1024
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
MODELS = {}
LOCK = Lock()
app = FastAPI(title="Parkinson MRI research backend")


def load_model(name):
    if name not in MODEL_NAMES:
        raise ValueError("Unsupported model")
    if name not in MODELS:
        path = WEIGHTS / f"best_parkinsons_{name}.pth"
        if not path.is_file():
            raise FileNotFoundError(f"Missing checkpoint for {name}")
        model = MRIClassifier(name)
        state = torch.load(path, map_location="cpu", weights_only=True)
        model.load_state_dict(state, strict=True)
        MODELS[name] = model.to(DEVICE).eval()
    return MODELS[name]


def decode_image(data):
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in {"PNG", "JPEG", "BMP", "TIFF"}:
                raise ValueError("Use PNG, JPEG, BMP or TIFF")
            if image.width * image.height > 20_000_000:
                raise ValueError("Image exceeds 20 megapixels")
            image.load()
            image = image.convert("L").convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid image") from exc
    return image


def analyze(data, name):
    image = decode_image(data)
    # Serialize model loading and gradient computation for predictable memory use.
    with LOCK:
        model = load_model(name)
        label, scores, original, overlay = predict(model, image, DEVICE)
    report_id = str(uuid4())
    pdf = make_report(report_id, name, label, scores, original, overlay)
    (REPORTS / f"{report_id}.pdf").write_bytes(pdf)
    buf = BytesIO()
    overlay.save(buf, format="PNG")
    return {"report_id": report_id, "model": name, "class": label,
            "scores": scores, "overlay_png": base64.b64encode(buf.getvalue()).decode(),
            "pdf_url": f"/reports/{report_id}"}


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "index.html").read_text(encoding="utf-8")


@app.get("/analysis", response_class=HTMLResponse)
def analysis_page():
    return (ROOT / "analysis.html").read_text(encoding="utf-8")


@app.get("/results/{report_id}", response_class=HTMLResponse)
def results_page(report_id: UUID):
    return (ROOT / "results.html").read_text(encoding="utf-8")


@app.get("/assets/{name}")
def asset(name: str):
    if name not in {"site.css", "analysis.js", "results.js"}:
        raise HTTPException(404)
    return FileResponse(ROOT / name)


def png_base64(image):
    buf = BytesIO()
    image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def compare(data):
    image = decode_image(data)
    results = {}
    with LOCK:
        for name in MODEL_NAMES:
            label, scores, original, overlay = predict(load_model(name), image, DEVICE)
            results[name] = {"class": label, "scores": scores, "overlay_png": png_base64(overlay)}
    report_id = str(uuid4())
    pdf = make_comparison_report(report_id, results, original)
    (REPORTS / f"{report_id}.pdf").write_bytes(pdf)
    payload = {"report_id": report_id, "models": results, "original_png": png_base64(original),
               "pdf_url": f"/reports/{report_id}"}
    (REPORTS / f"{report_id}.json").write_text(json.dumps(payload), encoding="utf-8")
    return {"report_id": report_id, "results_url": f"/results/{report_id}"}


@app.post("/compare")
async def compare_endpoint(request: Request):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Image exceeds 12 MB")
        data.extend(chunk)
    if not data:
        raise HTTPException(400, "Image required")
    try:
        return await run_in_threadpool(compare, bytes(data))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.get("/api/results/{report_id}")
def result_data(report_id: UUID):
    path = REPORTS / f"{report_id}.json"
    if not path.is_file():
        raise HTTPException(404, "Analysis not found")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/health")
def health():
    return {"status": "ok", "device": str(DEVICE), "models": {
        name: (WEIGHTS / f"best_parkinsons_{name}.pth").is_file() for name in MODEL_NAMES}}


@app.post("/predict")
async def prediction(request: Request, model: str = "densenet121"):
    if model not in MODEL_NAMES:
        raise HTTPException(400, "Unsupported model")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Image exceeds 12 MB")
        data.extend(chunk)
    if not data:
        raise HTTPException(400, "Image required")
    try:
        return await run_in_threadpool(analyze, bytes(data), model)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.get("/reports/{report_id}")
def get_report(report_id: UUID):
    path = REPORTS / f"{report_id}.pdf"
    if not path.is_file():
        raise HTTPException(404, "Report not found")
    return FileResponse(path, media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="{report_id}.pdf"',
                                 "Cache-Control": "no-store"})
