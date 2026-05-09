import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from state import State
from main import process_channel

_CHANNEL = {
    "name": "Ekonomi Kanalı",
    "channel_id": "UCtest123",
    "prompt": "Ekonomi promptu",
}

_VIDEO = {
    "video_id": "vid_new",
    "title": "Yeni Video",
    "published": "2026-05-09T10:00:00+00:00",
    "url": "https://www.youtube.com/watch?v=vid_new",
}


def test_successful_video_is_marked_processed(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("main.fetch_new_videos", return_value=[_VIDEO]):
        with patch("main.summarize_video", return_value="Özet metni"):
            with patch("main.send_message") as mock_send:
                with patch("main.format_summary", return_value="formatted msg"):
                    process_channel(_CHANNEL, state, "gkey", "ttoken", "chatid")

    assert state.is_processed("vid_new")
    mock_send.assert_called_once_with("formatted msg", "ttoken", "chatid", video_id="vid_new")


def test_gemini_failure_increments_attempts_but_does_not_mark_processed(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("main.fetch_new_videos", return_value=[_VIDEO]):
        with patch("main.summarize_video", side_effect=Exception("Gemini down")):
            with patch("main.send_message"):
                process_channel(_CHANNEL, state, "gkey", "ttoken", "chatid")

    assert not state.is_processed("vid_new")
    # attempt counter is at 1; next call should give 2
    assert state.increment_attempts("vid_new") == 2


def test_third_gemini_failure_marks_video_as_failed(tmp_path):
    state = State(tmp_path / "p.json")
    state.increment_attempts("vid_new")
    state.increment_attempts("vid_new")  # pre-set to 2

    with patch("main.fetch_new_videos", return_value=[_VIDEO]):
        with patch("main.summarize_video", side_effect=Exception("Gemini down")):
            with patch("main.send_message") as mock_send:
                process_channel(_CHANNEL, state, "gkey", "ttoken", "chatid")

    assert state.is_processed("vid_new")  # mark_failed counts as processed
    # A warning message should be sent to Telegram
    mock_send.assert_called_once()
    warning_text = mock_send.call_args[0][0]
    assert "⚠️" in warning_text


def test_no_new_videos_sends_nothing(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("main.fetch_new_videos", return_value=[]):
        with patch("main.send_message") as mock_send:
            process_channel(_CHANNEL, state, "gkey", "ttoken", "chatid")

    mock_send.assert_not_called()
