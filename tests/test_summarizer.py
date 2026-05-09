import pytest
from unittest.mock import patch, MagicMock
from summarizer import summarize_video, TranscriptUnavailableError

_URL = "https://www.youtube.com/watch?v=test123"
_TRANSCRIPT = "Merkez bankası faizi artırdı. Piyasalar tepki verdi."


def test_raises_transcript_unavailable_when_no_transcript():
    with patch("summarizer._fetch_transcript", side_effect=TranscriptUnavailableError("test123")):
        with pytest.raises(TranscriptUnavailableError):
            summarize_video(_URL, "prompt", "test-key")


def test_returns_summary_on_success():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Ekonomik özet burada."}}]
    }
    mock_response.raise_for_status = MagicMock()

    with patch("summarizer._fetch_transcript", return_value=_TRANSCRIPT):
        with patch("summarizer.requests.post", return_value=mock_response):
            result = summarize_video(_URL, "Ekonomi promptu", "test-key")

    assert result == "Ekonomik özet burada."


def test_retries_three_times_then_raises():
    with patch("summarizer._fetch_transcript", return_value=_TRANSCRIPT):
        with patch("summarizer.requests.post", side_effect=Exception("API unavailable")):
            with patch("summarizer.time.sleep"):
                with pytest.raises(Exception, match="API unavailable"):
                    summarize_video(_URL, "prompt", "test-key")


def test_transcript_text_is_sent_to_api():
    transcript = "Faiz kararı açıklandı."
    mock_response = MagicMock()
    mock_response.json.return_value = {"choices": [{"message": {"content": "özet"}}]}
    mock_response.raise_for_status = MagicMock()

    with patch("summarizer._fetch_transcript", return_value=transcript):
        with patch("summarizer.requests.post", return_value=mock_response) as mock_post:
            summarize_video(_URL, "Ekonomi promptu", "test-key")

    payload = mock_post.call_args[1]["json"]
    assert transcript in payload["messages"][0]["content"]
    assert payload["reasoning"]["enabled"] is True
