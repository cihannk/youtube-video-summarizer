import os

# Provide dummy values so config module-level validation passes during test collection.
# Individual tests that exercise config loading use importlib.reload() with their own patches.
os.environ.setdefault("OPENROUTER_API_KEY", "test-openrouter-key")
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "test-bot-token")
os.environ.setdefault("TELEGRAM_CHAT_ID", "test-chat-id")
