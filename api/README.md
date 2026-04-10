# VieNeu TTS API

FastAPI server — model auto-load on startup, auth, rate limiting, Swagger UI.

## Cấu trúc

```
api/VieNeu-TTS/
├── app/
│   ├── __init__.py        # App factory
│   ├── config.py          # Env config
│   ├── auth.py            # API key auth
│   ├── middleware.py       # Logging + rate limit
│   ├── engine.py          # TTS engine state + auto-init
│   ├── schemas.py         # Pydantic models
│   └── routers/
│       ├── engine.py      # /health
│       ├── voices.py      # /voices, /voices/{id}, /encode
│       ├── synthesis.py   # /synthesize, /synthesize/clone, /synthesize/batch
│       ├── streaming.py   # /stream, /stream/clone
│       ├── lora.py        # /lora/load, /lora/unload
│       └── utilities.py   # /extract-url
├── main.py
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Quick Start

```bash
# Linux / macOS (make)
make api-up          # CPU
make api-up-gpu      # GPU
make api-down        # Stop
make api-logs        # Logs

# Windows PowerShell
.\api\VieNeu-TTS\api.ps1 up        # CPU
.\api\VieNeu-TTS\api.ps1 up-gpu    # GPU
.\api\VieNeu-TTS\api.ps1 down      # Stop
.\api\VieNeu-TTS\api.ps1 logs      # Logs
```

Swagger UI: http://localhost:5000/docs

## Biến môi trường

| Biến | Mặc định | Mô tả |
|------|----------|-------|
| `VIENEU_MODE` | `turbo` | `turbo`, `turbo_gpu`, `standard`, `fast`, `remote`, `xpu` |
| `VIENEU_BACKBONE` | _(auto)_ | HuggingFace repo hoặc local path |
| `VIENEU_BACKBONE_DEVICE` | `cpu` | `cpu`, `cuda`, `mps`, `gpu` |
| `VIENEU_CODEC` | _(auto)_ | Codec repo (standard/fast) |
| `VIENEU_CODEC_DEVICE` | `cpu` | Device cho codec |
| `VIENEU_DECODER` | _(auto)_ | Decoder repo (turbo) |
| `VIENEU_ENCODER` | _(auto)_ | Encoder repo (turbo) |
| `VIENEU_BACKEND` | `standard` | turbo_gpu backend: `standard` / `lmdeploy` |
| `HF_TOKEN` | | HuggingFace token |
| `VIENEU_API_KEYS` | _(open access)_ | API keys, phân cách dấu phẩy |
| `VIENEU_RATE_LIMIT_RPM` | `60` | Request/phút per key |
| `VIENEU_PORT` | `5000` | Port |
| `VIENEU_LOG_LEVEL` | `INFO` | Log level |

Model tự load khi container start. Không cần gọi init.

---

## API Endpoints

| Method | Path | Mô tả |
|--------|------|--------|
| GET | `/api/tts/health` | Trạng thái engine |
| GET | `/api/tts/voices` | Danh sách giọng preset |
| GET | `/api/tts/voices/{id}` | Chi tiết giọng |
| POST | `/api/tts/synthesize` | Text → WAV |
| POST | `/api/tts/synthesize/clone` | Voice cloning TTS |
| POST | `/api/tts/synthesize/batch` | Batch TTS |
| POST | `/api/tts/stream` | Stream audio |
| POST | `/api/tts/stream/clone` | Stream + voice cloning |
| POST | `/api/tts/encode` | Encode reference audio → codes |
| POST | `/api/tts/lora/load` | Load LoRA adapter |
| POST | `/api/tts/lora/unload` | Unload LoRA |
| POST | `/api/tts/extract-url` | Trích xuất text từ URL |

---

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
| `VIENEU_MODE` | `turbo` | Engine mode: `turbo`, `turbo_gpu`, `standard`, `fast`, `remote`, `xpu` |
| `VIENEU_BACKBONE` | _(auto)_ | HuggingFace repo hoặc local path. Trống = dùng default của mode |
| `VIENEU_BACKBONE_DEVICE` | `cpu` | `cpu`, `cuda`, `mps`, `gpu` |
| `VIENEU_CODEC` | _(auto)_ | Codec repo (cho standard/fast) |
| `VIENEU_CODEC_DEVICE` | `cpu` | Device cho codec |
| `VIENEU_DECODER` | _(auto)_ | Decoder repo (cho turbo) |
| `VIENEU_ENCODER` | _(auto)_ | Encoder repo (cho turbo) |
| `VIENEU_BACKEND` | `standard` | Backend cho turbo_gpu: `standard` hoặc `lmdeploy` |
| `HF_TOKEN` | _(trống)_ | HuggingFace token cho private repos |
| `VIENEU_API_KEYS` | _(trống = open)_ | API keys, phân cách dấu phẩy |
| `VIENEU_RATE_LIMIT_RPM` | `60` | Request/phút per key. `0` = tắt |
| `VIENEU_HOST` | `0.0.0.0` | Bind host |
| `VIENEU_PORT` | `5000` | Bind port |
| `VIENEU_LOG_LEVEL` | `INFO` | Log level |

Model được tải tự động khi server start. `/api/tts/init` vẫn dùng được để switch model runtime.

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


## API Reference

### `GET /api/tts/health`

```json
{
  "status": "ok",
  "engine_loaded": true,
  "mode": "turbo",
  "backbone": "pnnbao-ump/VieNeu-TTS-v2-Turbo-GGUF",
  "codec": ""
}
```

### `GET /api/tts/voices`

```json
[
  {"id": "Tuyen", "name": "Tuyên (nam miền Bắc)"},
  {"id": "Ly", "name": "Ly (nữ miền Bắc)"}
]
```

### `GET /api/tts/voices/{voice_id}`

```json
{"id": "Tuyen", "text": "Xin chào...", "codes_length": 512}
```

### `POST /api/tts/synthesize`

```json
{
  "text": "Xin chào Việt Nam",
  "voice_id": "Tuyen",
  "temperature": 0.4,
  "top_k": 50,
  "max_chars": 256,
  "silence_p": 0.15,
  "crossfade_p": 0.0,
  "skip_normalize": false,
  "apply_watermark": true
}
```

Response: `audio/wav`. Headers: `X-Inference-Time`, `X-Audio-Duration`.

### `POST /api/tts/synthesize/clone` (multipart/form-data)

| Field | Type | Mô tả |
|-------|------|--------|
| `text` | string | Văn bản cần đọc |
| `ref_audio` | file | Audio mẫu 3-5 giây |
| `ref_text` | string | Transcript audio mẫu |
| `temperature` | float | 0.4 |
| `top_k` | int | 50 |

Response: `audio/wav`

### `POST /api/tts/synthesize/batch`

```json
{
  "texts": ["Câu một.", "Câu hai."],
  "voice_id": "Tuyen",
  "temperature": 1.0,
  "top_k": 50,
  "max_batch_size": 4
}
```

Response: `audio/wav` (combined)

### `POST /api/tts/stream`

```json
{"text": "Đoạn văn dài...", "voice_id": "Tuyen"}
```

Response: `audio/wav` chunked stream

### `POST /api/tts/stream/clone` (multipart/form-data)

Giống `/synthesize/clone`, response là stream.

### `POST /api/tts/encode` (multipart/form-data)

Upload `audio` file → `{"codes": [...], "length": 512}`

### `POST /api/tts/lora/load`

```json
{"lora_repo_id": "user/my-lora", "hf_token": null}
```

### `POST /api/tts/lora/unload`

No body. Response: `{"status": "ok", "unloaded": true}`

### `POST /api/tts/extract-url`

```json
{"url": "https://example.com/article", "max_chars": 5000}
```

Response: `{"title": "...", "text": "...", "char_count": 1234, "truncated": false}`

---

## Ví dụ curl

```bash
# Health
curl http://localhost:5000/api/tts/health

# Voices
curl http://localhost:5000/api/tts/voices

# Synthesize
curl -X POST http://localhost:5000/api/tts/synthesize \
  -H "Content-Type: application/json" \
  -d '{"text": "Xin chào Việt Nam", "voice_id": "Tuyen"}' \
  -o output.wav

# Voice cloning
curl -X POST http://localhost:5000/api/tts/synthesize/clone \
  -F "text=Xin chào" \
  -F "ref_audio=@reference.wav" \
  -F "ref_text=Nội dung audio mẫu" \
  -o cloned.wav

# Stream
curl -X POST http://localhost:5000/api/tts/stream \
  -H "Content-Type: application/json" \
  -d '{"text": "Đoạn văn dài..."}' \
  -o stream.wav

# Batch
curl -X POST http://localhost:5000/api/tts/synthesize/batch \
  -H "Content-Type: application/json" \
  -d '{"texts": ["Câu một.", "Câu hai."], "voice_id": "Tuyen"}' \
  -o batch.wav

# Encode reference
curl -X POST http://localhost:5000/api/tts/encode \
  -F "audio=@reference.wav"

# LoRA
curl -X POST http://localhost:5000/api/tts/lora/load \
  -H "Content-Type: application/json" \
  -d '{"lora_repo_id": "user/my-lora"}'

# Extract URL
curl -X POST http://localhost:5000/api/tts/extract-url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://vnexpress.net"}'
```

## HTTP Status Codes

| Code | Ý nghĩa |
|------|---------|
| 200 | OK |
| 400 | Request không hợp lệ |
| 401 | API key sai/thiếu |
| 404 | Voice không tìm thấy |
| 429 | Rate limit |
| 500 | Lỗi server |
| 503 | Engine chưa load xong |
