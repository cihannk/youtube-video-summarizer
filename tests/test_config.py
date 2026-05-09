import os
import importlib
import pytest
from unittest.mock import patch


def _reload_config(env: dict):
    with patch.dict(os.environ, env, clear=True):
        with patch("dotenv.load_dotenv"):
            import config
            importlib.reload(config)
            return config


def test_loads_all_required_vars():
    cfg = _reload_config({
        "OPENROUTER_API_KEY": "or-key",
        "TELEGRAM_BOT_TOKEN": "123:abc",
        "TELEGRAM_CHAT_ID": "-100999",
        "POLL_INTERVAL_MINUTES": "30",
    })
    assert cfg.OPENROUTER_API_KEY == "or-key"
    assert cfg.TELEGRAM_BOT_TOKEN == "123:abc"
    assert cfg.TELEGRAM_CHAT_ID == "-100999"
    assert cfg.POLL_INTERVAL_MINUTES == 30


def test_default_poll_interval_is_20():
    cfg = _reload_config({
        "OPENROUTER_API_KEY": "k",
        "TELEGRAM_BOT_TOKEN": "t",
        "TELEGRAM_CHAT_ID": "c",
    })
    assert cfg.POLL_INTERVAL_MINUTES == 20


def test_raises_on_missing_openrouter_key():
    with patch.dict(os.environ, {}, clear=True):
        with patch("dotenv.load_dotenv"):
            import config
            with pytest.raises(EnvironmentError, match="OPENROUTER_API_KEY"):
                importlib.reload(config)


def test_raises_on_missing_telegram_token():
    with patch.dict(os.environ, {"OPENROUTER_API_KEY": "k"}, clear=True):
        with patch("dotenv.load_dotenv"):
            import config
            with pytest.raises(EnvironmentError, match="TELEGRAM_BOT_TOKEN"):
                importlib.reload(config)
