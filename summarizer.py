import time
import logging
import requests
from urllib.parse import urlparse, parse_qs

from youtube_transcript_api import YouTubeTranscriptApi, CouldNotRetrieveTranscript

logger = logging.getLogger(__name__)

_MODEL = "deepseek/deepseek-v4-flash"
_API_URL = "https://openrouter.ai/api/v1/chat/completions"
_MAX_RETRIES = 3


class TranscriptUnavailableError(Exception):
    """Raised when a video has no transcript yet; caller should retry next cycle."""


def _extract_video_id(url: str) -> str:
    video_ids = parse_qs(urlparse(url).query).get("v", [])
    if not video_ids:
        raise ValueError(f"Cannot extract video ID from URL: {url}")
    return video_ids[0]


def _fetch_transcript(video_id: str) -> str:
    try:
        transcript = YouTubeTranscriptApi().fetch(video_id, languages=["tr", "en"])
        return " ".join(snippet.text for snippet in transcript)
    except CouldNotRetrieveTranscript as exc:
        raise TranscriptUnavailableError(f"No transcript for {video_id}") from exc


def summarize_video(youtube_url: str, prompt: str, api_key: str) -> str:
    video_id = _extract_video_id(youtube_url)
    transcript = _fetch_transcript(video_id)

    user_message = f"{prompt}\n\n---\n\nVideo Transcript:\n{transcript}"

    last_exc: Exception | None = None
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            response = requests.post(
                url=_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": _MODEL,
                    "messages": [{"role": "user", "content": user_message}],
                    "reasoning": {"enabled": True},
                },
                timeout=180,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as exc:
            last_exc = exc
            logger.warning("OpenRouter attempt %d/%d failed: %s", attempt, _MAX_RETRIES, exc)
            if attempt < _MAX_RETRIES:
                time.sleep(2 ** attempt)

    raise last_exc
