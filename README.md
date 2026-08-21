# Vox Flow Studio

Pipeline tạo video tài liệu: **topic/script → biên tập → chia cảnh → FlowKit/Google Flow → Vbee → subtitle → FFmpeg → MP4 1080p**.

## Kiến trúc

- `Planner`: dùng LLM tương thích OpenAI để viết/chỉnh script và sinh scene plan; không có API key sẽ dùng demo cố định.
- `FlowKitClient`: gọi REST API của FlowKit tại cổng 8100, tạo project/video/scenes, chờ image/video generation và tải clip.
- `VbeeClient`: adapter TTS bất đồng bộ; endpoint/payload có thể cần đổi theo gói Vbee của bạn.
- `Renderer`: tạo SRT, ghép clip, voice, subtitle và nhạc bằng FFmpeg.
- Vox Director/HyperFrames là cờ mở rộng. Bản này giữ interface nhưng không buộc cài, nên pipeline chính vẫn chạy độc lập.

## Chuẩn bị

1. Cài Python 3.10+, FFmpeg và Chrome.
2. Clone và chạy [FlowKit](https://github.com/crisng95/flowkit): cài requirements, load Chrome extension, mở Google Flow và đăng nhập, chạy `python -m agent.main`.
3. Kiểm tra `curl http://127.0.0.1:8100/health`; `extension_connected` cần là `true`.
4. Sao chép `.env.example` thành `.env`; điền Vbee (`VBEE_APP_ID`, token và voice code), LLM và URL FlowKit. Nếu tài khoản Vbee bắt buộc callback, đặt `VBEE_CALLBACK_URL` thành một HTTPS URL public; adapter cũng hỗ trợ polling `callback-result`.
5. Đặt `DRY_RUN=false` để thực sự gọi FlowKit/Vbee. Giữ `true` để kiểm tra plan không tốn quota.

> Google Flow/FlowKit phụ thuộc tài khoản, quota và model key hiện có. Đặt `FLOWKIT_MODEL_KEY` theo model mà FlowKit hiển thị; không giả định tài khoản nào luôn có “Veo 3.1 Low Priority”. Hãy tuân thủ điều khoản của Google và chỉ dùng phiên đăng nhập của chính bạn.

## Chạy

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Gửi demo:

```bash
curl -X POST http://127.0.0.1:8000/api/videos \\
  -H 'Content-Type: application/json' \\
  --data @demo/request.json
```

Lấy `id`, rồi kiểm tra `GET /api/jobs/{id}` và tải `GET /api/jobs/{id}/download`.

## Docker

`docker compose up --build`. Nếu FlowKit chạy trên máy host, đổi `FLOWKIT_BASE_URL=http://host.docker.internal:8100`.

## Production checklist

- Thay `JOBS` trong RAM bằng PostgreSQL/Redis và chạy worker Celery/RQ khi triển khai nhiều máy.
- Đặt reverse proxy, authentication, rate limit; không public cổng FlowKit/Chrome bridge.
- Lưu secret trong secret manager, không commit `.env`.
- Xác minh fact cho video người thật; lưu nguồn và thời điểm truy cập trong metadata.
- Chỉ dùng nhạc có quyền sử dụng. Monitor quota, timeout và retry theo từng nhà cung cấp.
- Vbee có nhiều phiên bản API/hợp đồng; xác nhận endpoint và trường response trong tài khoản trước khi bật production.

## Test

```bash
PYTHONPATH=. pytest -q
```

## Giới hạn tích hợp tùy chọn

Vox Director hiện được coi là một preprocessor tùy chọn: có thể map JSON scene của nó sang model `Plan`. HyperFrames nên nằm sau bước planning và trước render để sinh overlay/timeline. Hai adapter này không được giả lập khi chưa có API ổn định, vì pipeline cần báo lỗi rõ thay vì âm thầm tạo kết quả sai.
