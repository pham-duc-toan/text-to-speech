# VieNeu TTS API

Single FastAPI server — auth, rate limiting, structured logging, Swagger UI.

## Cấu trúc

```
api/VieNeu-TTS/
├── app/
│   ├── __init__.py        # App factory (create_app)
│   ├── config.py          # Env config, logger
│   ├── auth.py            # API key dependency
│   ├── middleware.py       # Request logging + rate limit
│   ├── engine.py          # TTS engine state + helpers
│   ├── schemas.py         # Pydantic request models
│   └── routers/
│       ├── engine.py      # /health, /init, /cleanup, /shutdown
│       ├── voices.py      # /voices, /voices/{id}, /encode
│       ├── synthesis.py   # /synthesize, /synthesize/clone, /synthesize/batch
│       ├── streaming.py   # /stream, /stream/clone
│       ├── lora.py        # /lora/load, /lora/unload
│       └── utilities.py   # /extract-url
├── main.py                # Entrypoint
├── Dockerfile             # Multi-stage: cpu / gpu targets
├── docker-compose.yml     # CPU + GPU profiles
├── .dockerignore
└── requirements.txt
```

## Chạy bằng Docker (khuyến nghị)

Có 2 target: `cpu` và `gpu`. Chọn theo phần cứng máy bạn.

### Cách 1: docker compose (đơn giản nhất)

```bash
# Chạy tất cả lệnh từ thư mục GỐC project (chứa pyproject.toml)

# ── CPU (turbo mode, chạy trên mọi máy) ──
docker compose -f api/VieNeu-TTS/docker-compose.yml --profile cpu up --build

# ── GPU (cần NVIDIA GPU + nvidia-container-toolkit) ──
docker compose -f api/VieNeu-TTS/docker-compose.yml --profile gpu up --build
```

Truyền env vars:

```bash
# Qua -e
docker compose -f api/VieNeu-TTS/docker-compose.yml --profile cpu up --build \
  -e VIENEU_API_KEYS="key1,key2"

# Hoặc tạo file .env ở thư mục gốc project
echo 'VIENEU_API_KEYS=my-secret-key' >> .env
echo 'VIENEU_RATE_LIMIT_RPM=30' >> .env
docker compose -f api/VieNeu-TTS/docker-compose.yml --profile cpu up --build
```

### Cách 2: docker build + run (linh hoạt hơn)

```bash
# Build (từ thư mục gốc project)
docker build -f api/VieNeu-TTS/Dockerfile --target cpu -t vieneu-api:cpu .
docker build -f api/VieNeu-TTS/Dockerfile --target gpu -t vieneu-api:gpu .

# Run CPU — không auth
docker run -p 5000:5000 \
  -v hf_cache:/root/.cache/huggingface \
  vieneu-api:cpu

# Run CPU — có auth + rate limit
docker run -p 5000:5000 \
  -e VIENEU_API_KEYS="my-key-1,my-key-2" \
  -e VIENEU_RATE_LIMIT_RPM=30 \
  -e VIENEU_LOG_LEVEL=DEBUG \
  -v hf_cache:/root/.cache/huggingface \
  vieneu-api:cpu

# Run GPU
docker run --gpus all -p 5000:5000 \
  -e VIENEU_API_KEYS="my-key" \
  -v hf_cache:/root/.cache/huggingface \
  vieneu-api:gpu
```

Swagger UI: http://localhost:5000/docs

### Volume quan trọng

`/root/.cache/huggingface` — cache model HuggingFace. Mount volume để tránh download lại mỗi lần restart:

```bash
-v hf_cache:/root/.cache/huggingface
```

## Chạy trực tiếp (không Docker)

```bash
cd api/VieNeu-TTS
pip install -r requirements.txt

# Không auth
python main.py

# Có auth
VIENEU_API_KEYS="key1,key2" VIENEU_RATE_LIMIT_RPM=30 python main.py
```

## Biến môi trường

| Biến | Mặc định | Mô tả |
|------|----------|-------|
| `VIENEU_API_KEYS` | _(trống = open access)_ | API keys, phân cách dấu phẩy |
| `VIENEU_RATE_LIMIT_RPM` | `60` | Request/phút per key. `0` = tắt |
| `VIENEU_HOST` | `0.0.0.0` | Bind host |
| `VIENEU_PORT` | `5000` | Bind port |
| `VIENEU_LOG_LEVEL` | `INFO` | Log level (DEBUG, INFO, WARNING, ERROR) |

Ví dụ chạy với auth:

```bash
VIENEU_API_KEYS="my-secret-key-1,my-secret-key-2" python main.py
```

## Authentication

Gửi header `X-API-Key` trong mỗi request (trừ `/api/tts/health`).
Nếu không set `VIENEU_API_KEYS` → server chạy open access.

---

## API Reference

### Engine

#### `GET /api/tts/health` — Health check

Không cần auth.

**Response:**
```json
{
  "status": "ok",
  "engine_loaded": true,
  "mode": "turbo",
  "backbone": "pnnbao-ump/VieNeu-TTS-v2-Turbo-GGUF",
  "codec": "",
  "optimization": { ... },
  "lora_loaded": false,
  "lora_repo": null
}
```

---

#### `POST /api/tts/init` — Khởi tạo engine

**Body (JSON):**
```json
{
  "mode": "turbo",
  "backbone_repo": "pnnbao-ump/VieNeu-TTS-v2-Turbo-GGUF",
  "backbone_device": "cpu",
  "codec_repo": null,
  "codec_device": "cpu",
  "decoder_repo": null,
  "encoder_repo": null,
  "hf_token": null,
  "memory_util": 0.3,
  "tp": 1,
  "enable_prefix_caching": false,
  "enable_triton": true,
  "backend": "standard"
}
```

| Field | Mô tả |
|-------|--------|
| `mode` | `turbo` (CPU GGUF), `turbo_gpu`, `standard` (PyTorch/GGUF), `fast` (LMDeploy GPU), `remote` (API), `xpu` (Intel) |
| `backbone_repo` | HuggingFace repo ID hoặc local path. Null = dùng default |
| `backbone_device` | `cpu`, `cuda`, `mps`, `gpu` |
| `codec_repo` | Codec repo (cho standard/fast mode) |
| `memory_util` | GPU memory fraction cho LMDeploy (0.0-1.0) |
| `tp` | Tensor parallel size |
| `backend` | Cho turbo_gpu: `standard` hoặc `lmdeploy` |

**Response:** `{"status": "ok", "mode": "turbo"}`

---

#### `POST /api/tts/cleanup` — Giải phóng GPU memory

**Response:** `{"status": "ok"}`

---

#### `POST /api/tts/shutdown` — Tắt engine, giải phóng tài nguyên

**Response:** `{"status": "ok"}`

---

### Voices

#### `GET /api/tts/voices` — Danh sách giọng preset

**Response:**
```json
[
  {"id": "Tuyen", "name": "Tuyên (nam miền Bắc)"},
  {"id": "Ly", "name": "Ly (nữ miền Bắc)"},
  ...
]
```

---

#### `GET /api/tts/voices/{voice_id}` — Chi tiết giọng

**Response:**
```json
{
  "id": "Tuyen",
  "text": "Xin chào, tôi là Tuyên...",
  "codes_length": 512
}
```

---

#### `POST /api/tts/encode` — Encode reference audio

Upload file audio → nhận speech codes để tái sử dụng.

**Request:** `multipart/form-data`
- `audio`: file audio (WAV, MP3, FLAC...)

**Response:**
```json
{
  "codes": [0, 1, 2, ...],
  "length": 512
}
```

---

### Synthesis

#### `POST /api/tts/synthesize` — Text to speech

**Body (JSON):**
```json
{
  "text": "Xin chào Việt Nam",
  "voice_id": "Tuyen",
  "ref_text": null,
  "temperature": 0.4,
  "top_k": 50,
  "max_chars": 256,
  "silence_p": 0.15,
  "crossfade_p": 0.0,
  "skip_normalize": false,
  "apply_watermark": true
}
```

| Field | Mô tả |
|-------|--------|
| `text` | Văn bản cần đọc (1-10000 ký tự) |
| `voice_id` | ID giọng preset. Null = giọng mặc định |
| `temperature` | Sampling temperature (0.0-2.0). Thấp = ổn định, cao = đa dạng |
| `top_k` | Top-K sampling (1-500) |
| `max_chars` | Kích thước chunk tối đa (50-1000) |
| `silence_p` | Khoảng lặng giữa các chunk (giây) |
| `crossfade_p` | Crossfade giữa các chunk (giây) |
| `skip_normalize` | Bỏ qua chuẩn hóa text |
| `apply_watermark` | Thêm watermark audio |

**Response:** `audio/wav` file

**Headers trả về:**
- `X-Inference-Time`: thời gian inference (giây)
- `X-Audio-Duration`: độ dài audio (giây)

---

#### `POST /api/tts/synthesize/clone` — Voice cloning

**Request:** `multipart/form-data`

| Field | Type | Mô tả |
|-------|------|--------|
| `text` | string | Văn bản cần đọc |
| `ref_audio` | file | Audio mẫu (3-5 giây) |
| `ref_text` | string | Nội dung audio mẫu (bắt buộc cho standard/fast, tùy chọn cho turbo) |
| `temperature` | float | 0.4 |
| `top_k` | int | 50 |
| `max_chars` | int | 256 |
| `skip_normalize` | bool | false |
| `apply_watermark` | bool | true |

**Response:** `audio/wav` file

---

#### `POST /api/tts/synthesize/batch` — Batch TTS

**Body (JSON):**
```json
{
  "texts": ["Câu một.", "Câu hai.", "Câu ba."],
  "voice_id": "Tuyen",
  "temperature": 1.0,
  "top_k": 50,
  "max_batch_size": 4,
  "skip_normalize": false,
  "apply_watermark": true
}
```

**Response:** `audio/wav` file (tất cả câu ghép lại, có silence 0.15s giữa các đoạn)

---

### Streaming

#### `POST /api/tts/stream` — Stream audio real-time

**Body (JSON):**
```json
{
  "text": "Đoạn văn dài...",
  "voice_id": "Tuyen",
  "temperature": 0.4,
  "top_k": 50,
  "max_chars": 256,
  "skip_normalize": false
}
```

**Response:** `audio/wav` stream (chunked transfer). Client nhận WAV header rồi PCM data liên tục.

---

#### `POST /api/tts/stream/clone` — Stream với voice cloning

**Request:** `multipart/form-data` (giống `/synthesize/clone` nhưng không có `apply_watermark`)

**Response:** `audio/wav` stream

---

### LoRA

#### `POST /api/tts/lora/load` — Load LoRA adapter

Chỉ hoạt động ở mode `standard` (PyTorch backbone).

**Body (JSON):**
```json
{
  "lora_repo_id": "user/my-lora-adapter",
  "hf_token": null
}
```

**Response:** `{"status": "ok", "loaded": true, "lora_repo": "user/my-lora-adapter"}`

---

#### `POST /api/tts/lora/unload` — Unload LoRA

Khôi phục weights gốc.

**Response:** `{"status": "ok", "unloaded": true}`

---

### Utilities

#### `POST /api/tts/extract-url` — Trích xuất text từ URL

**Body (JSON):**
```json
{
  "url": "https://example.com/article",
  "max_chars": 5000
}
```

**Response:**
```json
{
  "title": "Tiêu đề bài viết",
  "text": "Nội dung bài viết...",
  "char_count": 1234,
  "truncated": false
}
```

---

## Ví dụ curl

```bash
# Init engine (turbo CPU)
curl -X POST http://localhost:5000/api/tts/init \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"mode": "turbo"}'

# Synthesize
curl -X POST http://localhost:5000/api/tts/synthesize \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"text": "Xin chào Việt Nam", "voice_id": "Tuyen"}' \
  -o output.wav

# Voice cloning
curl -X POST http://localhost:5000/api/tts/synthesize/clone \
  -H "X-API-Key: your-key" \
  -F "text=Xin chào" \
  -F "ref_audio=@reference.wav" \
  -F "ref_text=Nội dung audio mẫu" \
  -o cloned.wav

# Stream
curl -X POST http://localhost:5000/api/tts/stream \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"text": "Đoạn văn dài cần stream..."}' \
  -o streamed.wav

# Batch
curl -X POST http://localhost:5000/api/tts/synthesize/batch \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"texts": ["Câu một.", "Câu hai."], "voice_id": "Tuyen"}' \
  -o batch.wav

# Encode reference (lấy codes để tái sử dụng)
curl -X POST http://localhost:5000/api/tts/encode \
  -H "X-API-Key: your-key" \
  -F "audio=@reference.wav"

# Load LoRA (standard mode)
curl -X POST http://localhost:5000/api/tts/lora/load \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"lora_repo_id": "user/my-lora"}'

# Extract URL text
curl -X POST http://localhost:5000/api/tts/extract-url \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"url": "https://vnexpress.net/some-article"}'
```

## HTTP Status Codes

| Code | Ý nghĩa |
|------|---------|
| 200 | Thành công |
| 400 | Request không hợp lệ |
| 401 | API key sai hoặc thiếu |
| 404 | Voice không tìm thấy |
| 429 | Rate limit exceeded |
| 500 | Lỗi server / inference |
| 503 | Engine chưa khởi tạo |
