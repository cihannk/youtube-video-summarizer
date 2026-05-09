import pytest
from unittest.mock import patch, MagicMock
from gemini_client import summarize_video


def _make_client_mock(return_value=None, side_effect=None):
    mock_client = MagicMock()
    if side_effect:
        mock_client.models.generate_content.side_effect = side_effect
    else:
        mock_response = MagicMock()
        mock_response.text = return_value
        mock_client.models.generate_content.return_value = mock_response
    return mock_client


def test_returns_summary_text_on_success():
    mock_client = _make_client_mock(return_value="Ekonomik özet burada.")

    with patch("gemini_client.genai.Client", return_value=mock_client):
        result = summarize_video(
            youtube_url="https://www.youtube.com/watch?v=test123",
            prompt="Ekonomi promptu",
            api_key="test-key",
        )

    assert result == "Ekonomik özet burada."
    mock_client.models.generate_content.assert_called_once()


def test_retries_three_times_then_raises():
    mock_client = _make_client_mock(side_effect=Exception("API unavailable"))

    with patch("gemini_client.genai.Client", return_value=mock_client):
        with patch("gemini_client.time.sleep"):
            with pytest.raises(Exception, match="API unavailable"):
                summarize_video(
                    youtube_url="https://www.youtube.com/watch?v=test123",
                    prompt="prompt",
                    api_key="test-key",
                )

    assert mock_client.models.generate_content.call_count == 3


def test_succeeds_on_second_attempt_after_transient_error():
    mock_response = MagicMock()
    mock_response.text = "Özet"
    mock_client = _make_client_mock(
        side_effect=[Exception("transient"), mock_response]
    )

    with patch("gemini_client.genai.Client", return_value=mock_client):
        with patch("gemini_client.time.sleep"):
            result = summarize_video(
                youtube_url="https://www.youtube.com/watch?v=test123",
                prompt="prompt",
                api_key="test-key",
            )

    assert result == "Özet"
    assert mock_client.models.generate_content.call_count == 2
