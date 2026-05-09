# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Does

A polling daemon that monitors YouTube channels via RSS, fetches transcripts, summarizes them using an LLM via OpenRouter, and delivers the summaries to a Telegram chat. Runs as a systemd service on a Raspberry Pi (`egemen.local`).

## Deployment

**The project runs exclusively on the Raspberry Pi (`egemen.local`). After every change, deploy immediately:**

```bash
# Deploy to Raspberry Pi (requires paramiko: pip install paramiko)
python deploy.py
```

`deploy.py` SSHes into `egemen.local`, uploads all project files, installs dependencies into a venv, writes the systemd unit file, and restarts the `youtube-summarizer.service`. The `.env` file must exist locally before deploying.

To reset the state (re-process videos), delete `processed.json` on the Pi:
```bash
ssh egemen@egemen.local "rm -f ~/cihado-daily/processed.json && sudo systemctl restart youtube-summarizer.service"
```

## Local Commands (tests only)

```bash
# Install dependencies locally (for running tests)
pip install -r requirements.txt

# Run all tests
pytest

# Run a single test file
pytest tests/test_summarizer.py

# Run a single test by name
pytest tests/test_main.py::test_successful_video_is_marked_processed
```

## Environment Variables

Copy `.env.example` to `.env` and fill in:

- `OPENROUTER_API_KEY` — LLM API key (required)
- `TELEGRAM_BOT_TOKEN` — Telegram bot token (required)
- `TELEGRAM_CHAT_ID` — Target chat/channel ID (required)
- `POLL_INTERVAL_MINUTES` — Default `20`

## Architecture

The main loop in `main.py` drives everything:

1. **`poller.py`** — Fetches the YouTube RSS feed for each channel and returns videos not yet seen by `State`.
2. **`summarizer.py`** — Pulls the transcript via `youtube-transcript-api` (Turkish preferred, English fallback), then calls the OpenRouter API (`deepseek/deepseek-v4-flash` with reasoning enabled). Raises `TranscriptUnavailableError` when there is no transcript yet — caller skips silently and retries next cycle.
3. **`telegram_client.py`** — Formats and sends the message. Long messages are split into 4080-char chunks with `(N/M)` prefixes. On send failure, writes a `failed_<video_id>.txt` fallback file.
4. **`state.py`** — JSON-backed (`processed.json`) tracker for processed video IDs, failed video IDs, and per-video attempt counts. A video is considered "seen" if it appears in either list.

**Error handling flow in `main.py::process_channel`:**
- `TranscriptUnavailableError` → skip silently, no attempt increment (transcript may appear later).
- Any other exception → increment attempt counter; on the 3rd failure, mark as permanently failed and notify Telegram.

## Channel Configuration

`channels.json` is an array of channel objects with `name`, `channel_id`, and `prompt`. The `prompt` is the per-channel instruction sent to the LLM along with the transcript.

## Tests

`conftest.py` sets dummy env vars so `config.py`'s module-level validation passes during test collection. Tests that specifically test config loading use `importlib.reload()` with their own patches.

## Security Rules

- **Never commit `.env`** — it is git-ignored. It contains live API keys and bot tokens.
- **Never commit `processed.json`** — it is git-ignored. It is runtime state, not source code.
- Use `.env.example` with placeholder values as the only committed credential template.
- Do not log or print actual API keys, tokens, or chat IDs anywhere in the code.

