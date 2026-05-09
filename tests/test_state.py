import pytest
from pathlib import Path
from state import State


def test_unknown_video_is_not_processed(tmp_path):
    s = State(tmp_path / "p.json")
    assert s.is_processed("vid_abc") is False


def test_mark_processed_persists_across_reload(tmp_path):
    path = tmp_path / "p.json"
    s = State(path)
    s.mark_processed("vid_abc")
    assert State(path).is_processed("vid_abc") is True


def test_mark_failed_counts_as_processed(tmp_path):
    s = State(tmp_path / "p.json")
    s.mark_failed("vid_abc")
    assert s.is_processed("vid_abc") is True


def test_increment_attempts_returns_new_count(tmp_path):
    s = State(tmp_path / "p.json")
    assert s.increment_attempts("vid_abc") == 1
    assert s.increment_attempts("vid_abc") == 2
    assert s.increment_attempts("vid_abc") == 3


def test_attempt_count_persists_across_reload(tmp_path):
    path = tmp_path / "p.json"
    s = State(path)
    s.increment_attempts("vid_abc")
    s.increment_attempts("vid_abc")
    s2 = State(path)
    assert s2.increment_attempts("vid_abc") == 3


def test_mark_processed_clears_attempt_counter(tmp_path):
    path = tmp_path / "p.json"
    s = State(path)
    s.increment_attempts("vid_abc")
    s.mark_processed("vid_abc")
    s2 = State(path)
    assert s2.increment_attempts("vid_abc") == 1  # counter reset
