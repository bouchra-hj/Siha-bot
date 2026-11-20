# -*- coding: utf-8 -*-
"""Siha-bot – assistant santé Telegram (darija / ar / fr).

Entry point. Run with:
    export SIHA_BOT_TOKEN=123456:ABC...
    python bot.py
"""

import logging
import os
import time
import unicodedata

import requests

import config
from storage import Storage
from tokens import KEYWORDS, KEYWORD_ADVICE, STRINGS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("siha-bot")

API_URL = "https://api.telegram.org/bot{token}/{method}"


class TelegramClient:
    def __init__(self, token: str):
        self._token = token

    def call(self, method: str, payload: dict) -> dict:
        response = requests.post(
            API_URL.format(token=self._token, method=method),
            json=payload,
            timeout=15,
        )
        response.raise_for_status()
        body = response.json()
        if not body.get("ok"):
            raise RuntimeError(f"Telegram API error on {method}: {body}")
        return body["result"]

    def send(self, chat_id: int, text: str) -> None:
        self.call("sendMessage", {"chat_id": chat_id, "text": text})

    def get_updates(self, offset: int) -> list:
        return self.call(
            "getUpdates",
            {"offset": offset + 1, "timeout": 30, "allowed_updates": ["message"]},
        )


def normalize_lang(lang):
    return lang if lang in config.SUPPORTED_LANGUAGES else config.DEFAULT_LANGUAGE


def fold(text: str) -> str:
    lowered = text.lower()
    return "".join(
        char
        for char in unicodedata.normalize("NFD", lowered)
        if not unicodedata.combining(char)
    )


def lang_of(storage: Storage, chat_id: int) -> str:
    return normalize_lang(storage.get_lang(chat_id))


def handle_command(storage: Storage, chat_id: int, text: str) -> list:
    lang = lang_of(storage, chat_id)
    strings = STRINGS[lang]
    command, _, argument = text.strip().partition(" ")

    if command == "/start":
        return [strings["welcome"], strings["disclaimer"]]
    if command == "/help":
        return [strings["help"]]
    if command == "/lang":
        lang_arg = argument.strip().lower()
        if lang_arg in config.SUPPORTED_LANGUAGES:
            storage.set_lang(chat_id, lang_arg)
            return [STRINGS[lang_arg]["lang_set"]]
        return [strings["lang_prompt"]]
    if command == "/symptoms":
        return [strings["symptoms_prompt"]]
    if command == "/advice":
        return [strings["advice"]]
    return []


def analyse_text(storage: Storage, chat_id: int, text: str) -> str:
    lang = lang_of(storage, chat_id)
    strings = STRINGS[lang]
    lowered = fold(text)

    matches = [
        keyword
        for keyword, variants in KEYWORDS[lang].items()
        if any(fold(variant) in lowered for variant in variants)
    ]
    if not matches:
        return f"{strings['kb_title']}\n\n{strings['kb_none']}\n\n{strings['disclaimer']}"

    lines = [strings["kb_title"], ""]
    for keyword in matches:
        lines.append(f"• {KEYWORD_ADVICE[keyword][lang]}")
    lines.append("")
    lines.append(strings["disclaimer"])
    return "\n".join(lines)


def process_message(storage: Storage, message: dict) -> list:
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    if not text:
        return []
    if text.startswith("/"):
        replies = handle_command(storage, chat_id, text)
        return replies or [STRINGS[lang_of(storage, chat_id)]["unknown"]]
    storage.add_symptom(chat_id, text)
    return [analyse_text(storage, chat_id, text)]


def run() -> None:
    error = config.validate()
    if error:
        log.error(error)
        raise SystemExit(1)

    storage = Storage(os.path.join(config.DATA_DIR, "store.json"))
    client = TelegramClient(config.BOT_TOKEN)
    log.info("Siha-bot started (polling).")
    offset = 0
    while True:
        try:
            for update in client.get_updates(offset):
                offset = max(offset, update["update_id"])
                message = update.get("message")
                if not message:
                    continue
                for reply in process_message(storage, message):
                    client.send(message["chat"]["id"], reply)
        except requests.RequestException as exc:
            log.warning("Network error: %s; retrying in 5s", exc)
            time.sleep(5)


if __name__ == "__main__":
    run()
