"""Screening module sante mentale base sur une selection du DSM-5.

Detecte des expressions d'administrations psychologiques en darija / arabe / francais,
gere le mot-cle de crise (suicide / auto-destruction) et fournit des questions d'ecoute,
des conseils et une orientation (psychiatre / psychologue). Ne remplace jamais un diagnostic.
"""
import json
import os

from ..config import DATA_DIR
from .normalize import normalize_text, token_forms


class MentalHealthScreening:
    def __init__(self, data_dir: str | None = None, emergency=None):
        path = os.path.join(data_dir or DATA_DIR, "mental_health.json")
        with open(path, encoding="utf-8") as f:
            self.data = json.load(f)
        self.emergency = emergency  # EmergencyService optionnel pour les numeros
        self.disorders = {d["id"]: d for d in self.data.get("disorders", [])}
        # index : id -> liste de phrases, chaque phrase = liste de sets(token_forms)
        self._index = {
            rid: self._compile_exprs(dis.get("expressions", {}))
            for rid, dis in self.disorders.items()
        }
        self._crisis_index = self._compile_exprs(
            self.data.get("crisis", {}).get("expressions", {})
        )

    @staticmethod
    def _compile_exprs(by_lang: dict) -> list[list[list[set]]]:
        compiled = []
        for exprs in by_lang.values():
            for phrase in exprs:
                toks = [token_forms(normalize_text(t, map_arabizi_digits=True))
                        for t in normalize_text(phrase).split()]
                # chaque position = union des formes du token (token brut + sans prefixes)
                if toks:
                    compiled.append([set(forms) for forms in toks])
        return compiled

    @staticmethod
    def _match(positive_index, tokens: list[str]) -> list[str]:
        # chaque token du texte -> set des formes (token brut + sans prefixes arabes)
        forms = [set(token_forms(t)) for t in tokens]
        matched = []
        for iid, phrases in positive_index.items():
            hit = False
            for phrase in phrases:
                n = len(phrase)
                if n == 0 or len(forms) < n:
                    continue
                for start in range(len(forms) - n + 1):
                    window = forms[start:start + n]
                    if all(bool(a & b) for a, b in zip(phrase, window)):
                        hit = True
                        break
                if hit:
                    break
            if hit:
                matched.append(iid)
        return matched

    def screen_text(self, text: str) -> list[str]:
        tokens = normalize_text(text).split()
        return self._match(self._index, tokens)

    def is_crisis(self, text: str) -> bool:
        tokens = normalize_text(text).split()
        return self._match_single(tokens)

    def _match_single(self, tokens: list[str]) -> bool:
        forms = [set(token_forms(t)) for t in tokens]
        for phrase in self._crisis_index:
            n = len(phrase)
            if n == 0 or len(forms) < n:
                continue
            for start in range(len(forms) - n + 1):
                window = forms[start:start + n]
                if all(bool(a & b) for a, b in zip(phrase, window)):
                    return True
        return False

    def reload(self):
        """Recharge mental_health.json apres une modification (voir /knowledge/reload)."""
        self.__init__()

    def get(self, disorder_id: str) -> dict | None:
        return self.disorders.get(disorder_id)

    def localized(self, obj, lang: str):
        if isinstance(obj, dict):
            return obj.get(lang) or obj.get("darija") or obj.get("fr") or obj.get("ar")
        return obj

    def crisis_reply(self, lang: str) -> str:
        return self.localized(self.data.get("crisis", {}).get("reply", {}), lang) or (
            "Situation de crise : appelez les secours (150 / 19 / 177) ou allez a l'hopital le plus proche."
        )
