import asyncio
import httpx
from app.config import Settings


class VbeeClient:
    """Adapter for the asynchronous Vbee TTS API."""
    def __init__(self, cfg: Settings): self.cfg = cfg

    async def synthesize(self, text: str, output):
        missing = [
            name for name, value in {
                "VBEE_APP_ID": self.cfg.vbee_app_id,
                "VBEE_API_KEY": self.cfg.vbee_api_key,
                "VBEE_VOICE_CODE": self.cfg.vbee_voice_code,
            }.items() if not value
        ]
        if missing:
            raise RuntimeError(f"Thiếu cấu hình Vbee: {', '.join(missing)}")

        headers={"Authorization": f"Bearer {self.cfg.vbee_api_key}", "Content-Type":"application/json"}
        body={
            "app_id": self.cfg.vbee_app_id,
            "input_text": text,
            "voice_code": self.cfg.vbee_voice_code,
            "audio_type": "mp3",
            "bitrate": 128,
            "speed_rate": 1.0,
        }
        if self.cfg.vbee_callback_url:
            body["callback_url"] = self.cfg.vbee_callback_url

        base = self.cfg.vbee_base_url.rstrip('/')
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(f"{base}/tts", headers=headers, json=body)
            self._raise_for_response(response, "tạo yêu cầu")
            data = response.json()
            self._raise_for_business_error(data)

            url = self._find(data, "audio_link", "audio_url")
            if url:
                return await self._download(client, url, output)

            request_id = self._find(data, "request_id", "task_id")
            if not request_id:
                raise RuntimeError(f"Vbee không trả về request_id: {data}")

            loop = asyncio.get_running_loop()
            deadline = loop.time() + self.cfg.vbee_timeout_seconds
            while loop.time() < deadline:
                await asyncio.sleep(self.cfg.vbee_poll_interval_seconds)
                state = await self._poll(client, base, str(request_id), headers)
                self._raise_for_business_error(state)
                url = self._find(state, "audio_link", "audio_url")
                if url:
                    return await self._download(client, url, output)
                if self._has_failed_status(state):
                    raise RuntimeError(f"Vbee tổng hợp thất bại: {state}")
        raise TimeoutError("Vbee TTS quá thời gian")

    async def _poll(self, client, base, request_id, headers):
        """Support both Vbee status polling and callback-result contracts."""
        status_response = await client.get(f"{base}/tts/{request_id}", headers=headers)
        if status_response.status_code not in {404, 405}:
            self._raise_for_response(status_response, "kiểm tra trạng thái")
            state = status_response.json()
            if self._find(state, "audio_link", "audio_url") or self._has_failed_status(state):
                return state

        callback_response = await client.get(
            f"{base}/tts/{request_id}/callback-result", headers=headers
        )
        if callback_response.status_code in {404, 202}:
            return {"status": "IN_PROGRESS"}
        self._raise_for_response(callback_response, "lấy callback-result")
        return callback_response.json()

    @staticmethod
    async def _download(client, url, output):
        audio = await client.get(url)
        audio.raise_for_status()
        output.write_bytes(audio.content)
        return str(output)

    @staticmethod
    def _find(data, *keys):
        if not isinstance(data, dict):
            return None
        for key in keys:
            value = data.get(key)
            if value not in (None, ""):
                return value
        for nested_key in ("result", "payload", "data"):
            found = VbeeClient._find(data.get(nested_key), *keys)
            if found not in (None, ""):
                return found
        return None

    @staticmethod
    def _has_failed_status(data):
        if not isinstance(data, dict):
            return False
        status = data.get("status")
        if status == 0 or (isinstance(status, str) and status.upper() in {"FAILED", "FAILURE", "ERROR", "CANCELLED"}):
            return True
        return any(
            VbeeClient._has_failed_status(data.get(key))
            for key in ("result", "payload", "data")
        )

    @staticmethod
    def _raise_for_business_error(data):
        if VbeeClient._has_failed_status(data):
            message = VbeeClient._find(data, "error_message", "message", "error_code")
            raise RuntimeError(f"Vbee báo lỗi: {message or data}")

    @staticmethod
    def _raise_for_response(response, action):
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = response.text[:1000]
            raise RuntimeError(
                f"Vbee lỗi HTTP {response.status_code} khi {action}: {detail}"
            ) from exc
