from __future__ import annotations

import asyncio
from io import BytesIO
from pathlib import Path
from typing import Optional

from PIL import Image


class FashnVtonError(RuntimeError):
    pass


_PIPELINE_CACHE: dict[tuple[str, Optional[str]], object] = {}
_GENERATION_LOCK = asyncio.Lock()


class FashnVtonClient:
    def __init__(self, weights_dir: Path, device: Optional[str], timeout_seconds: int) -> None:
        self.weights_dir = weights_dir
        self.device = device
        self.timeout_seconds = timeout_seconds

    async def generate_try_on(
        self,
        person_bytes: bytes,
        garment_bytes: bytes,
        category: str,
        garment_photo_type: str,
        num_timesteps: int,
        guidance_scale: float,
        seed: int,
        segmentation_free: bool,
    ) -> bytes:
        if not self.weights_dir.exists():
            raise FashnVtonError(
                f"FASHN weights were not found at '{self.weights_dir}'. "
                "Run: python scripts/download_fashn_weights.py --weights-dir ./weights."
            )

        if _GENERATION_LOCK.locked():
            raise FashnVtonError("Another FASHN generation is already running. Wait for it to finish before starting a new one.")

        async with _GENERATION_LOCK:
            try:
                return await asyncio.wait_for(
                    asyncio.to_thread(
                        self._generate_sync,
                        person_bytes,
                        garment_bytes,
                        category,
                        garment_photo_type,
                        num_timesteps,
                        guidance_scale,
                        seed,
                        segmentation_free,
                    ),
                    timeout=self.timeout_seconds,
                )
            except TimeoutError as exc:
                raise FashnVtonError(f"FASHN generation timed out after {self.timeout_seconds}s") from exc

    def _generate_sync(
        self,
        person_bytes: bytes,
        garment_bytes: bytes,
        category: str,
        garment_photo_type: str,
        num_timesteps: int,
        guidance_scale: float,
        seed: int,
        segmentation_free: bool,
    ) -> bytes:
        try:
            from fashn_vton import TryOnPipeline
        except ImportError as exc:
            raise FashnVtonError(
                "The official FASHN VTON package is not installed. "
                "Install it from https://github.com/fashn-AI/fashn-vton-1.5."
            ) from exc

        try:
            person_image = Image.open(BytesIO(person_bytes)).convert("RGB")
            garment_image = Image.open(BytesIO(garment_bytes)).convert("RGB")
            pipeline = self._get_pipeline(TryOnPipeline)
            result = pipeline(
                person_image=person_image,
                garment_image=garment_image,
                category=category,
                garment_photo_type=garment_photo_type,
                num_samples=1,
                num_timesteps=num_timesteps,
                guidance_scale=guidance_scale,
                seed=seed,
                segmentation_free=segmentation_free,
            )
        except Exception as exc:
            raise FashnVtonError(str(exc)) from exc

        output = BytesIO()
        result.images[0].save(output, format="PNG")
        return output.getvalue()

    def _get_pipeline(self, pipeline_class: object) -> object:
        key = (str(self.weights_dir.resolve()), self.device)
        if key not in _PIPELINE_CACHE:
            _PIPELINE_CACHE[key] = pipeline_class(weights_dir=key[0], device=self.device)
        return _PIPELINE_CACHE[key]
