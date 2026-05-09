import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from telegram_client import format_summary, send_message


def _mock_ok_response():
    r = MagicMock()
    r.raise_for_status.return_value = None
    return r


def test_format_summary_includes_all_fields():
    result = format_summary(
        channel_name="Ekonomi Kanalı",
        title="Piyasa Analizi",
        published="2026-05-09T10:00:00+00:00",
        summary="Detaylı özet.",
        url="https://www.youtube.com/watch?v=abc123",
    )
    assert "Ekonomi Kanalı" in result
    assert "Piyasa Analizi" in result
    assert "2026-05-09" in result
    assert "Detaylı özet." in result
    assert "https://www.youtube.com/watch?v=abc123" in result


def test_send_message_posts_to_telegram():
    with patch("telegram_client.requests.post", return_value=_mock_ok_response()) as mock_post:
        send_message("Merhaba", "123:tok", "-100chat", video_id="vid_001")

    mock_post.assert_called_once()
    payload = mock_post.call_args[1]["json"]
    assert payload["chat_id"] == "-100chat"
    assert payload["text"] == "Merhaba"


def test_send_message_splits_text_longer_than_4096_chars():
    long_text = "x" * 9000  # 3 parts: 4096 + 4096 + 808

    with patch("telegram_client.requests.post", return_value=_mock_ok_response()) as mock_post:
        send_message(long_text, "123:tok", "-100chat", video_id="vid_001")

    assert mock_post.call_count == 3


def test_send_message_saves_fallback_file_on_failure(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # fallback file is created in the working dir

    with patch("telegram_client.requests.post", side_effect=Exception("network down")):
        send_message("Özet", "tok", "chat", video_id="vid_001")

    fallback = tmp_path / "failed_vid_001.txt"
    assert fallback.exists()
    assert fallback.read_text(encoding="utf-8") == "Özet"
