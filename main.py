import json
import logging
import logging.handlers
import time
from pathlib import Path

import config
from poller import fetch_new_videos
from summarizer import summarize_video, TranscriptUnavailableError
from telegram_client import send_message, format_summary
from state import State

_MAX_CYCLE_ATTEMPTS = 3
_STATE_FILE = Path("processed.json")
_CHANNELS_FILE = Path("channels.json")


def _setup_logging():
    handler = logging.handlers.TimedRotatingFileHandler(
        "app.log", when="midnight", backupCount=7, encoding="utf-8"
    )
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[handler, logging.StreamHandler()],
    )


def _load_channels() -> list[dict]:
    return json.loads(_CHANNELS_FILE.read_text(encoding="utf-8"))


def process_channel(
    channel: dict,
    state: State,
    openrouter_key: str,
    tg_token: str,
    chat_id: str,
):
    logger = logging.getLogger(__name__)
    new_videos = fetch_new_videos(channel["channel_id"], state)

    for video in new_videos:
        video_id = video["video_id"]

        try:
            summary = summarize_video(video["url"], channel["prompt"], openrouter_key)
        except TranscriptUnavailableError:
            logger.info("Transcript not ready for %s, will retry next cycle.", video_id)
            continue
        except Exception as exc:
            attempts = state.increment_attempts(video_id)
            logger.error(
                "Summarization failed for %s (cycle attempt %d/%d): %s",
                video_id, attempts, _MAX_CYCLE_ATTEMPTS, exc,
            )
            if attempts >= _MAX_CYCLE_ATTEMPTS:
                state.mark_failed(video_id)
                send_message(
                    f"⚠️ Video işlenemedi ({_MAX_CYCLE_ATTEMPTS} deneme sonrası):\n"
                    f"{video['title']}\n🔗 {video['url']}",
                    tg_token,
                    chat_id,
                    video_id=video_id,
                )
                logger.error("Permanently skipped video %s", video_id)
            continue

        message = format_summary(
            channel_name=channel["name"],
            title=video["title"],
            published=video["published"],
            summary=summary,
            url=video["url"],
        )
        try:
            send_message(message, tg_token, chat_id, video_id=video_id)
        except Exception as exc:
            attempts = state.increment_attempts(video_id)
            logger.error(
                "Telegram send failed for %s (attempt %d/%d): %s",
                video_id, attempts, _MAX_CYCLE_ATTEMPTS, exc,
            )
            if attempts >= _MAX_CYCLE_ATTEMPTS:
                state.mark_failed(video_id)
                logger.error("Permanently skipped video %s after %d Telegram failures", video_id, _MAX_CYCLE_ATTEMPTS)
            continue

        state.mark_processed(video_id)
        logger.info("Processed video %s: %s", video_id, video["title"])


def _retry_failed_files(state: State, tg_token: str, chat_id: str):
    logger = logging.getLogger(__name__)
    for failed_file in sorted(Path(".").glob("failed_*.txt")):
        video_id = failed_file.stem.removeprefix("failed_")
        text = failed_file.read_text(encoding="utf-8")
        try:
            send_message(text, tg_token, chat_id, video_id=video_id)
            failed_file.unlink()
            if not state.is_processed(video_id):
                state.mark_processed(video_id)
            logger.info("Resent and cleared failed file for video %s", video_id)
        except Exception as exc:
            logger.warning("Retry of failed file for video %s skipped: %s", video_id, exc)


def _run_once(state: State, channels: list[dict]):
    _retry_failed_files(state, config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
    for channel in channels:
        process_channel(
            channel,
            state,
            config.OPENROUTER_API_KEY,
            config.TELEGRAM_BOT_TOKEN,
            config.TELEGRAM_CHAT_ID,
        )


def main():
    _setup_logging()
    logger = logging.getLogger(__name__)
    state = State(_STATE_FILE)
    channels = _load_channels()
    interval = config.POLL_INTERVAL_MINUTES * 60

    logger.info(
        "YouTube Auto-Summarizer started. %d channel(s), polling every %d min.",
        len(channels),
        config.POLL_INTERVAL_MINUTES,
    )

    while True:
        logger.info("Polling...")
        _run_once(state, channels)
        logger.info("Sleeping %d seconds.", interval)
        time.sleep(interval)


if __name__ == "__main__":
    main()
