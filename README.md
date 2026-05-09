# youtube-video-summarizer

A polling daemon that monitors YouTube channels via RSS, fetches video transcripts, summarizes them with an LLM (via OpenRouter), and delivers the summaries to a Telegram chat. Runs as a systemd service on a Raspberry Pi.

## How It Works

1. **Poller** — fetches the YouTube RSS feed for each configured channel and returns videos not yet processed.
2. **Summarizer** — pulls the transcript via `youtube-transcript-api` (Turkish preferred, English fallback), then calls the OpenRouter API (`deepseek/deepseek-v4-flash` with reasoning enabled). Raises `TranscriptUnavailableError` when no transcript exists yet — the video is silently retried next cycle.
3. **Telegram client** — formats and sends the summary. Long messages are split into 4080-character chunks with `(N/M)` prefixes. On send failure, writes a `failed_<video_id>.txt` fallback file.
4. **State** — JSON-backed (`processed.json`) tracker for processed video IDs, failed video IDs, and per-video attempt counts.

Error handling: `TranscriptUnavailableError` → silent skip. Any other exception → attempt counter incremented; after 3 failures the video is marked permanently failed and a Telegram notification is sent.

## Setup

### Prerequisites

- Python 3.11+
- A Telegram bot token and target chat ID
- An [OpenRouter](https://openrouter.ai) API key

### Configuration

```bash
cp .env.example .env
# Fill in the values in .env
```

| Variable | Description | Default |
|---|---|---|
| `OPENROUTER_API_KEY` | OpenRouter LLM API key | required |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token | required |
| `TELEGRAM_CHAT_ID` | Target chat or channel ID | required |
| `POLL_INTERVAL_MINUTES` | How often to poll for new videos | `20` |

### Channel Configuration

Edit `channels.json` — an array of channel objects:

```json
[
  {
    "name": "Channel Name",
    "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxxxx",
    "prompt": "Summarize this video in Turkish, focusing on key insights."
  }
]
```

## Deployment (Raspberry Pi)

The project runs as a systemd service on a Raspberry Pi (`egemen.local`). After every change, deploy with:

```bash
pip install paramiko
python deploy.py
```

`deploy.py` SSHes into `egemen.local`, uploads all project files, installs dependencies into a venv, writes the systemd unit file, and restarts `youtube-summarizer.service`.

To reset state and re-process all videos:

```bash
ssh egemen@egemen.local "rm -f ~/cihado-daily/processed.json && sudo systemctl restart youtube-summarizer.service"
```

## Local Development

```bash
pip install -r requirements.txt

# Run all tests
pytest

# Run a specific test file
pytest tests/test_summarizer.py
```

## Project Structure

```
├── main.py              # Main polling loop
├── poller.py            # YouTube RSS feed fetcher
├── summarizer.py        # Transcript fetcher + LLM summarizer
├── telegram_client.py   # Telegram message sender
├── state.py             # Persistent state (processed.json)
├── config.py            # Environment variable loader
├── channels.json        # Channel list and per-channel prompts
├── deploy.py            # Raspberry Pi deployment script
└── tests/               # Pytest test suite
```

## Security

- `.env` is git-ignored — never commit real credentials.
- Use `.env.example` as a template; it contains only placeholder values.
