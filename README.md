# FASHN VTON Studio

A single-model virtual try-on app built only around the official `fashn-AI/fashn-vton-1.5` Python pipeline.

The service exposes a browser UI and one generation API for this model only.

## Weights

Download the official FASHN VTON v1.5 weights before generating:

```bash
pip install -r requirements.txt
pip install --no-deps "git+https://github.com/fashn-AI/fashn-vton-1.5.git"
python scripts/download_fashn_weights.py --weights-dir ./weights
```

The weights directory must contain:

- `model.safetensors`
- `dwpose/yolox_l.onnx`
- `dwpose/dw-ll_ucoco_384.onnx`

The human parser weights are warmed into the Hugging Face cache by the same script.

## Run Locally

```bash
pip install -r requirements.txt
pip install --no-deps "git+https://github.com/fashn-AI/fashn-vton-1.5.git"
python scripts/download_fashn_weights.py --weights-dir ./weights
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`.

## Run With Docker

```bash
docker compose up --build
```

The container expects FASHN weights at `/models/fashn-vton-1.5`, backed by the `fashn_weights` volume. Populate that volume before generation, or bind-mount a local `./weights` folder if you prefer.

## API

### `POST /v1/try-on`

Multipart form fields:

- `person_image`: source person image
- `garment_image`: garment image
- `category`: `tops`, `bottoms`, or `one-pieces`
- `garment_photo_type`: `flat-lay` or `model`
- `num_timesteps`: default `6` for Docker CPU; use `30` on a real GPU for better quality
- `guidance_scale`: default `1.5`
- `seed`: default `42`
- `segmentation_free`: default `true`

Example:

```bash
curl -X POST "http://localhost:8000/v1/try-on" \
  -F "category=tops" \
  -F "garment_photo_type=flat-lay" \
  -F "num_timesteps=6" \
  -F "guidance_scale=1.5" \
  -F "person_image=@./person.jpg" \
  -F "garment_image=@./garment.jpg" \
  --output result.png
```

### `GET /health`

Returns:

```json
{"status":"ok","model":"fashn-vton-1.5"}
```

## Configuration

Environment variables:

- `FASHN_WEIGHTS_DIR`: official FASHN weights directory, default `./weights`
- `FASHN_DEVICE`: optional device override such as `cuda` or `cpu`
- `REQUEST_TIMEOUT_SECONDS`: maximum generation wait time, default `7200`
- `MAX_UPLOAD_MB`: upload limit per image
