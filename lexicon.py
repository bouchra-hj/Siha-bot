"""SAHABOT — lexique clinique trilingue (darija / arabe / francais).

Facade unique pour la reconnaissance d'expressions dans les messages patients :
- symptomes physiques : app.core.detector (base symptoms_trilingual.json)
- sante mentale (selection DSM-5) : app.core.mental_health (base mental_health.json)

 utilisee par ai_engine.py ; detectora aussi les messages melangeant les langues.
"""
from __future__ import annotations

from app.core.detector import SymptomDetector
from app.core.mental_health import MentalHealthScreening
from app.core.normalize import normalize_text
from app.knowledge.kb import KnowledgeBase


class Lexicon:
    """Registre des expressions cliniques presentes dans la base de donnees."""

    def __init__(self, data_dir=None):
        self.kb = KnowledgeBase()
        self.symptoms = SymptomDetector(self.kb.symptoms)
        self.mh = MentalHealthScreening()
    # ---------- detection ----------
    def detect_symptoms(self, text: str, lang: str | None = None) -> list[str]:
        analysis = self.symptoms.analyze(text, lang or "darija")
        return analysis.symptoms

    def detect_mental(self, text: str) -> list[str]:
        return self.mh.screen_text(text)

    def is_crisis(self, text: str) -> bool:
        return self.mh.is_crisis(text)

    def words(self, text: str) -> list[str]:
        return normalize_text(text).split()

    def labels(self, symptom_ids: list[str], lang: str = "fr") -> list[str]:
        out = []
        for sid in symptom_ids:
            sym = self.kb.get(sid)
            label = (sym or {}).get("label", {})
            out.append(label.get(lang) or label.get("fr") or sid)
        return out


_lex: Lexicon | None = None


def get_lexicon() -> Lexicon:
    global _lex
    if _lex is None:
        _lex = Lexicon()
    return _lex
