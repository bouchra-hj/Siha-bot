"""Arborescence de questions de depistage (anamnese contextuelle).

Chaque arbre repond a un drapeau (mh_depression, mh_anxiety...) :
la question suivante depend de la reponse precedente (mots-cles),
comme une anamnese reelle : "je me sens triste" -> D'ou vient ce
sentiment ? -> depuis quand ? -> sommeil ? -> appetit ? ...
"""
from __future__ import annotations

import json
import os

from ..config import DATA_DIR
from ..core.normalize import normalize_text


class DialogueTrees:
    def __init__(self, data_dir: str | None = None):
        self.path = os.path.join(data_dir or DATA_DIR, "dialogue_tree.json")
        self.trees: dict = self._load()

    def _load(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f).get("trees", {})
        except (OSError, json.JSONDecodeError):
            return {}

    def reload(self):
        self.trees = self._load()

    def has(self, flag: str) -> bool:
        return flag in self.trees

    def start(self, flag: str) -> str | None:
        return (self.trees.get(flag) or {}).get("start")

    def node(self, flag: str, node_id: str | None) -> dict | None:
        return (self.trees.get(flag) or {}).get("nodes", {}).get(node_id or "")

    def localized(self, node: dict | None, lang: str) -> str:
        if not node:
            return ""
        q = node.get("q", {})
        return q.get(lang) or q.get("darija") or q.get("fr") or q.get("ar") or ""

    def route(self, flag: str, current_node: str | None, answer: str,
              lang: str) -> tuple[str | None, str]:
        """Choisit le noeud suivant selon la reponse -> (next_id, acknowledgment)."""
        node = self.node(flag, current_node)
        if not node:
            return None, ""
        answer_n = normalize_text(answer or "")
        chosen = None
        for branch in node.get("branches", []):
            if branch.get("default"):
                continue
            keywords = [normalize_text(k) for k in branch.get("any", [])]
            if any(k in answer_n for k in keywords if k):
                chosen = branch
                break
        if chosen is None:
            for branch in node.get("branches", []):
                if branch.get("default"):
                    chosen = branch
                    break
        if not chosen:
            return None, ""
        ack_map = chosen.get("ack", {}) or {}
        ack = (ack_map.get(lang) or ack_map.get("darija")
               or ack_map.get("fr") or ack_map.get("ar") or "")
        return chosen.get("next"), ack
