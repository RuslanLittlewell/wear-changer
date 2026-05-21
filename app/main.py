from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.fashn_client import FashnVtonClient, FashnVtonError

app = FastAPI(title="FASHN VTON Studio", version="1.0.0")
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(static_dir / "index.html")


def get_fashn(settings: Settings = Depends(get_settings)) -> FashnVtonClient:
    return FashnVtonClient(
        weights_dir=settings.fashn_weights_dir,
        device=settings.fashn_device,
        timeout_seconds=settings.request_timeout_seconds,
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "model": "fashn-vton-1.5"}


@app.post("/v1/try-on")
async def try_on(
    person_image: UploadFile = File(...),
    garment_image: UploadFile = File(...),
    category: str = Form("tops"),
    garment_photo_type: str = Form("flat-lay"),
    num_timesteps: int = Form(6),
    guidance_scale: float = Form(1.5),
    seed: int = Form(42),
    segmentation_free: bool = Form(True),
    settings: Settings = Depends(get_settings),
    fashn: FashnVtonClient = Depends(get_fashn),
) -> Response:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    person_bytes = await _read_limited(person_image, max_bytes)
    garment_bytes = await _read_limited(garment_image, max_bytes)

    try:
        image_bytes = await fashn.generate_try_on(
            person_bytes=person_bytes,
            garment_bytes=garment_bytes,
            category=_normalize_category(category),
            garment_photo_type=_normalize_garment_photo_type(garment_photo_type),
            num_timesteps=_normalize_int(num_timesteps, "num_timesteps", 1, 80),
            guidance_scale=_normalize_float(guidance_scale, "guidance_scale", 0.0, 10.0),
            seed=_normalize_int(seed, "seed", 0, 2_147_483_647),
            segmentation_free=segmentation_free,
        )
    except FashnVtonError as exc:
        raise HTTPException(status_code=502, detail=f"FASHN VTON request failed: {exc}") from exc

    return Response(
        content=image_bytes,
        media_type="image/png",
        headers={"Content-Disposition": 'inline; filename="fashn-vton-result.png"'},
    )


def _normalize_category(category: str) -> str:
    allowed = {"tops", "bottoms", "one-pieces"}
    normalized = category.strip().lower()
    if normalized not in allowed:
        raise HTTPException(
            status_code=400,
            detail="category must be one of: tops, bottoms, one-pieces",
        )
    return normalized


def _normalize_garment_photo_type(garment_photo_type: str) -> str:
    allowed = {"model", "flat-lay"}
    normalized = garment_photo_type.strip().lower()
    if normalized not in allowed:
        raise HTTPException(
            status_code=400,
            detail="garment_photo_type must be one of: model, flat-lay",
        )
    return normalized


def _normalize_int(value: int, name: str, minimum: int, maximum: int) -> int:
    if value < minimum or value > maximum:
        raise HTTPException(status_code=400, detail=f"{name} must be between {minimum} and {maximum}")
    return value


def _normalize_float(value: float, name: str, minimum: float, maximum: float) -> float:
    if value < minimum or value > maximum:
        raise HTTPException(status_code=400, detail=f"{name} must be between {minimum} and {maximum}")
    return value


async def _read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    content = await upload.read()
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"{upload.filename} exceeds upload limit")
    if not content:
        raise HTTPException(status_code=400, detail=f"{upload.filename} is empty")
    return content
