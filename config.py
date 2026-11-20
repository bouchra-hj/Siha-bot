"""Configuration for Siha-bot.

All secrets come from environment variables (never hardcode tokens).
"""

import os


BOT_TOKEN = os.environ.get("SIHA_BOT_TOKEN", "")

DEFAULT_LANGUAGE = os.environ.get("SIHA_LANG", "ar")

SUPPORTED_LANGUAGES = ("ar", "fr", "darija")

DATA_DIR = os.environ.get("SIHA_DATA_DIR", "data")


def validate() -> str | None:
    if not BOT_TOKEN:
        return (
            "Missing bot token. Set the SIHA_BOT_TOKEN environment variable "
            "(e.g. `export SIHA_BOT_TOKEN=123:abc...`)."
        )
    if DEFAULT_LANGUAGE not in SUPPORTED_LANGUAGES:
        return f"SIHA_LANG must be one of: {', '.join(SUPPORTED_LANGUAGES)}"
    return None
