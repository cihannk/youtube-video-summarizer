import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from state import State
from poller import fetch_new_videos


def _make_entry(video_id: str, title: str, published: str, link: str):
    e = MagicMock()
    e.yt_videoid = video_id
    e.title = title
    e.published = published
    e.link = link
    return e


def _make_feed(entries, bozo=False):
    f = MagicMock()
    f.entries = entries
    f.bozo = bozo
    f.bozo_exception = Exception("network error") if bozo else None
    return f


def test_returns_only_unprocessed_videos(tmp_path):
    state = State(tmp_path / "p.json")
    state.mark_processed("vid_old")

    entries = [
        _make_entry("vid_old", "Old", "2026-05-08T00:00:00+00:00", "https://youtube.com/watch?v=vid_old"),
        _make_entry("vid_new", "New", "2026-05-09T00:00:00+00:00", "https://youtube.com/watch?v=vid_new"),
    ]

    with patch("poller.feedparser.parse", return_value=_make_feed(entries)):
        result = fetch_new_videos("UCtest", state)

    assert len(result) == 1
    assert result[0]["video_id"] == "vid_new"
    assert result[0]["title"] == "New"
    assert result[0]["url"] == "https://youtube.com/watch?v=vid_new"
    assert result[0]["published"] == "2026-05-09T00:00:00+00:00"


def test_returns_empty_list_on_feed_error(tmp_path):
    state = State(tmp_path / "p.json")

    with patch("poller.feedparser.parse", return_value=_make_feed([], bozo=True)):
        result = fetch_new_videos("UCtest", state)

    assert result == []


def test_caps_at_three_most_recent_videos(tmp_path):
    state = State(tmp_path / "p.json")

    entries = [
        _make_entry(f"vid_{i:03d}", f"Video {i}", "2026-05-09T00:00:00+00:00", f"https://youtube.com/watch?v=vid_{i:03d}")
        for i in range(10)
    ]

    with patch("poller.feedparser.parse", return_value=_make_feed(entries)):
        result = fetch_new_videos("UCtest", state)

    assert len(result) == 3
    assert [r["video_id"] for r in result] == ["vid_000", "vid_001", "vid_002"]


def test_returns_empty_list_when_all_videos_processed(tmp_path):
    state = State(tmp_path / "p.json")
    state.mark_processed("vid_001")

    entries = [_make_entry("vid_001", "Old", "2026-05-08T00:00:00+00:00", "https://youtube.com/watch?v=vid_001")]

    with patch("poller.feedparser.parse", return_value=_make_feed(entries)):
        result = fetch_new_videos("UCtest", state)

    assert result == []
