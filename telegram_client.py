import logging
import requests
from pathlib import Path

logger = logging.getLogger(__name__)

_API = "https://api.telegram.org/bot{token}/sendMessage"
_MAX_CHARS = 4080  # leave headroom for (N/M) prefix added in send_message


def format_summary(
    channel_name: str, title: str, published: str, summary: str, url: str
) -> str:
    date = published[:10] if published else "?"
    return (
        f"📺 [{channel_name}] — {title}\n"
        f"🕐 Yayın tarihi: {date}\n\n"
        f"{summary}\n\n"
        f"🔗 {url}"
    )


def _split(text: str) -> list[str]:
    parts = []
    while text:
        parts.append(text[:_MAX_CHARS])
        text = text[_MAX_CHARS:]
    return parts


def send_message(text: str, bot_token: str, chat_id: str, video_id: str = "unknown"):
    api_url = _API.format(token=bot_token)
    parts = _split(text)
    multi = len(parts) > 1

    for i, part in enumerate(parts, 1):
        body = (f"({i}/{len(parts)}) " + part) if multi else part
        try:
            response = requests.post(
                api_url,
                json={"chat_id": chat_id, "text": body},
                timeout=30,
            )
            response.raise_for_status()
            logger.info("Telegram part %d/%d sent for video %s", i, len(parts), video_id)
        except Exception as exc:
            logger.error("Telegram send failed for video %s: %s", video_id, exc)
            fallback = Path(f"failed_{video_id}.txt")
            fallback.write_text(text, encoding="utf-8")
            logger.info("Summary saved to %s", fallback)
            raise
