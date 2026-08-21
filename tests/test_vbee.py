from app.services.vbee import VbeeClient


def test_finds_request_id_in_nested_result():
    data = {"status": 1, "result": {"request_id": "request-123"}}
    assert VbeeClient._find(data, "request_id", "task_id") == "request-123"


def test_finds_audio_link_in_callback_payload():
    data = {
        "status": 1,
        "result": {
            "payload": {
                "status": "SUCCESS",
                "audio_link": "https://cdn.example/audio.mp3",
            }
        },
    }
    assert VbeeClient._find(data, "audio_link", "audio_url") == "https://cdn.example/audio.mp3"
    assert not VbeeClient._has_failed_status(data)


def test_detects_nested_failure():
    data = {"status": 1, "result": {"payload": {"status": "FAILURE"}}}
    assert VbeeClient._has_failed_status(data)


def test_detects_vbee_business_error():
    data = {"status": 0, "error_code": "INVALID_TOKEN", "error_message": "Token không hợp lệ"}
    try:
        VbeeClient._raise_for_business_error(data)
    except RuntimeError as exc:
        assert "Token không hợp lệ" in str(exc)
        return
    assert False, "Expected Vbee business error"
