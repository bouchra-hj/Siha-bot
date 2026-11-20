# -*- coding: utf-8 -*-
"""JSON-file storage for user language preference and symptom history."""

import json
import os
import threading


class Storage:
    def __init__(self, path: str):
        self._path = path
        self._lock = threading.Lock()
        self._data = {"langs": {}, "symptoms": {}}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                self._data.update(loaded)
        except (json.JSONDecodeError, OSError):
            pass

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self._path) or ".", exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as fh:
            json.dump(self._data, fh, ensure_ascii=False, indent=2)

    def get_lang(self, chat_id: int) -> str | None:
        with self._lock:
            return self._data["langs"].get(str(chat_id))

    def set_lang(self, chat_id: int, lang: str) -> None:
        with self._lock:
            self._data["langs"][str(chat_id)] = lang
            self._save()

    def add_symptom(self, chat_id: int, text: str) -> None:
        with self._lock:
            history = self._data["symptoms"].setdefault(str(chat_id), [])
            history.append(text)
            del history[:-50]
            self._save()

    def get_symptoms(self, chat_id: int) -> list:
        with self._lock:
            return list(self._data["symptoms"].get(str(chat_id), []))
