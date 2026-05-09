import time
import logging
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

_MODEL = "gemini-2.5-pro-preview-05-06"
_MAX_RETRIES = 3


def summarize_video(youtube_url: str, prompt: str, api_key: str) -> str:
    client = genai.Client(api_key=api_key)
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part(file_data=types.FileData(file_uri=youtube_url)),
                types.Part(text=prompt),
            ],
        )
    ]

    last_exc: Exception | None = None
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(model=_MODEL, contents=contents)
            return response.text
        except Exception as exc:
            last_exc = exc
            logger.warning("Gemini attempt %d/%d failed: %s", attempt, _MAX_RETRIES, exc)
            if attempt < _MAX_RETRIES:
                time.sleep(2 ** attempt)

    raise last_exc
