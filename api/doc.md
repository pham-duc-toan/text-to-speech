START NHANH:
(linux)
make api-up 
(win)
.\api\VieNeu-TTS\api.ps1 up 
	docker compose -f api/VieNeu-TTS/docker-compose.yml --profile cpu up --build -d

(linux)
make api-up-gpu
	docker compose -f api/VieNeu-TTS/docker-compose.yml --profile gpu up --build -d

make api-down:
	docker compose -f api/VieNeu-TTS/docker-compose.yml --profile cpu --profile gpu down
(win)
.\api\VieNeu-TTS\api.ps1 down

(linux)
make api-logs:
	docker logs vieneu-api-cpu -f
(win)
.\api\VieNeu-TTS\api.ps1 logs

POSTMAN:
1. Health check (không cần init)
curl -X GET http://localhost:5000/api/tts/health
2. Init engine (bắt buộc trước khi dùng)
curl -X POST http://localhost:5000/api/tts/init \
  -H "Content-Type: application/json" \
  -d "{\"mode\": \"turbo\"}"
3. Health check lại — verify engine_loaded: true
curl -X GET http://localhost:5000/api/tts/health
4. Danh sách giọng
curl -X GET http://localhost:5000/api/tts/voices
5. Chi tiết 1 giọng (thay Tuyen bằng id lấy từ bước 4)
curl -X GET http://localhost:5000/api/tts/voices/Tuyen
6. Synthesize — lưu ra file wav
curl -X POST http://localhost:5000/api/tts/synthesize \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Xin chào, đây là VieNeu TTS chạy trên Docker.\", \"voice_id\": \"Tuyen\", \"temperature\": 0.4, \"top_k\": 50}" \
  --output output.wav
7. Synthesize với đầy đủ params
curl -X POST http://localhost:5000/api/tts/synthesize \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Hôm nay thời tiết rất đẹp, tôi muốn đi dạo.\", \"voice_id\": \"Tuyen\", \"temperature\": 0.6, \"top_k\": 80, \"max_chars\": 256, \"silence_p\": 0.2, \"apply_watermark\": true}" \
  --output output_full.wav
8. Batch TTS
curl -X POST http://localhost:5000/api/tts/synthesize/batch \
  -H "Content-Type: application/json" \
  -d "{\"texts\": [\"Câu đầu tiên.\", \"Câu thứ hai.\", \"Câu thứ ba.\"], \"voice_id\": \"Tuyen\"}" \
  --output batch.wav
9. Stream TTS
curl -X POST http://localhost:5000/api/tts/stream \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Đây là đoạn văn dài để test streaming audio từ VieNeu TTS.\", \"voice_id\": \"Tuyen\"}" \
  --output stream.wav
10. Encode reference audio (cần có file wav mẫu)
curl -X POST http://localhost:5000/api/tts/encode \
  -F "audio=@examples/audio_ref/example.wav"
11. Voice cloning — synthesize (cần file wav mẫu)
curl -X POST http://localhost:5000/api/tts/synthesize/clone \
  -F "text=Xin chào, tôi đang clone giọng nói." \
  -F "ref_audio=@examples/audio_ref/example.wav" \
  -F "ref_text=Nội dung của file audio mẫu" \
  --output clone.wav
12. Voice cloning — stream
curl -X POST http://localhost:5000/api/tts/stream/clone \
  -F "text=Đây là streaming với giọng clone." \
  -F "ref_audio=@examples/audio_ref/example.wav" \
  -F "ref_text=Nội dung của file audio mẫu" \
  --output stream_clone.wav
13. Extract URL
curl -X POST http://localhost:5000/api/tts/extract-url \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://vnexpress.net\", \"max_chars\": 1000}"
14. Cleanup GPU memory
curl -X POST http://localhost:5000/api/tts/cleanup
15. Shutdown engine
curl -X POST http://localhost:5000/api/tts/shutdown