#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import hf_hub_download


def download_tryon_model(weights_dir: Path) -> None:
    print("Downloading FASHN VTON model.safetensors...")
    hf_hub_download(
        repo_id="fashn-ai/fashn-vton-1.5",
        filename="model.safetensors",
        local_dir=weights_dir,
    )


def download_dwpose(weights_dir: Path) -> None:
    dwpose_dir = weights_dir / "dwpose"
    dwpose_dir.mkdir(parents=True, exist_ok=True)

    for filename in ("yolox_l.onnx", "dw-ll_ucoco_384.onnx"):
        print(f"Downloading DWPose {filename}...")
        hf_hub_download(
            repo_id="fashn-ai/DWPose",
            filename=filename,
            local_dir=dwpose_dir,
        )


def warm_human_parser_cache() -> None:
    print("Warming FASHN human parser cache...")
    from fashn_human_parser import FashnHumanParser

    FashnHumanParser(device="cpu")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download official FASHN VTON v1.5 weights.")
    parser.add_argument("--weights-dir", type=Path, default=Path("weights"))
    args = parser.parse_args()

    weights_dir = args.weights_dir.resolve()
    weights_dir.mkdir(parents=True, exist_ok=True)

    download_tryon_model(weights_dir)
    download_dwpose(weights_dir)
    warm_human_parser_cache()
    print(f"Done. Weights are ready in: {weights_dir}")


if __name__ == "__main__":
    main()
