import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from state import State
from summarizer import TranscriptUnavailableError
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
                    process_channel(_CHANNEL, state, "orkey", "ttoken", "chatid")

    assert state.is_processed("vid_new")
    mock_send.assert_called_once_with("formatted msg", "ttoken", "chatid", video_id="vid_new")


def test_summarization_failure_increments_attempts_but_does_not_mark_processed(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("main.fetch_new_videos", return_value=[_VIDEO]):
        with patch("main.summarize_video", side_effect=Exception("LLM down")):
            with patch("main.send_message"):
                process_channel(_CHANNEL, state, "orkey", "ttoken", "chatid")

    assert not state.is_processed("vid_new")
    assert state.increment_attempts("vid_new") == 2


def test_third_failure_marks_video_as_failed(tmp_path):
    state = State(tmp_path / "p.json")
    state.increment_attempts("vid_new")
    state.increment_attempts("vid_new")  # pre-set to 2

    with patch("main.fetch_new_videos", return_value=[_VIDEO]):
        with patch("main.summarize_video", side_effect=Exception("LLM down")):
            with patch("main.send_message") as mock_send:
                process_channel(_CHANNEL, state, "orkey", "ttoken", "chatid")

    assert state.is_processed("vid_new")
    mock_send.assert_called_once()
    assert "⚠️" in mock_send.call_args[0][0]


def test_transcript_unavailable_skips_without_incrementing_attempts(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("main.fetch_new_videos", return_value=[_VIDEO]):
        with patch("main.summarize_video", side_effect=TranscriptUnavailableError("not ready")):
            with patch("main.send_message") as mock_send:
                process_channel(_CHANNEL, state, "orkey", "ttoken", "chatid")

    assert not state.is_processed("vid_new")
    assert state.increment_attempts("vid_new") == 1  # never incremented before
    mock_send.assert_not_called()


def test_no_new_videos_sends_nothing(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("main.fetch_new_videos", return_value=[]):
        with patch("main.send_message") as mock_send:
            process_channel(_CHANNEL, state, "orkey", "ttoken", "chatid")

    mock_send.assert_not_called()
