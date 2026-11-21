"""Persistance legere (JSON) : les donnees patientines survivent au restart.

Stocke dans data/runtime_state.json :
- comptes patients crees a l'execution,
- etat web par patient (rapport partage, consentement, check-ins, notes,
  alertes, rendez-vous),
- retouche sur les patients de demo (notes / alertes / RDV du docteur).

Ecriture atomique (tmp + os.replace) pour ne jamais corrompre le fichier.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from .config import DATA_DIR

_LOCK = threading.Lock()
PATH = Path(os.environ.get("TABIB_RUNTIME_STATE", str(DATA_DIR / "runtime_state.json")))


def load_persisted() -> dict:
    try:
        return json.loads(PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_persisted(payload: dict) -> None:
    with _LOCK:
        tmp = PATH.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        os.replace(tmp, PATH)
