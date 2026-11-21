"""SAHABOT Clinical — moteur IA d'analyse des messages (couche unique).

Cette couche est la seule interface entre l'application web (app.py) et les
moteurs cliniques du dossier `app/` :
- reconnaissance d'expressions en darija / arabe / francais (mixed inclusivement),
- questions de suivi intelligentes, une a la fois,
- niveaux d'urgence GREEN / ORANGE / RED,
- protocole de crise (priorite absolue).

Sortie contractuelle (JSON structurable) :
    language, detected_symptoms, urgency, follow_up_question, summary,
    crisis, reply, speak, dossier_number, phase, mental_flags, advice.

SAHABOT n'est PAS un outil de diagnostic et ne remplace jamais un medecin.
"""
from __future__ import annotations

import json
import os
import threading

from app.core.language import detect_language
from app.dialogue.agent import MedicalAgent
from app.dialogue.session import new_dossier_number
from lexicon import get_lexicon

URGENCY_COLORS = {
    "EMERGENCY": "RED",
    "CONSULT_URGENT": "ORANGE",
    "CONSULT": "ORANGE",
    "SELF_CARE": "GREEN",
}

URGENCY_FR = {
    "GREEN": "Routine — consultation normale",
    "ORANGE": "Bientot — rendez-vous sous 72h",
    "RED": "Urgent — prise en charge immediate",
}

URGENCY_UI = {
    "GREEN": {"darija": "عادي — تقدر تسنا الراندفو العادي", "ar": "عادي — يمكنك انتظار موعد عادي", "fr": "Routine — consultation normale"},
    "ORANGE": {"darija": "مهم — خاص راندفو قريب (fأقل من 72 ساعة)", "ar": "مهم — موعد قريب مطلوب (قل من 72 ساعة)", "fr": "Important — rendez-vous sous 72h"},
    "RED": {"darija": "مستعجل — اتصل ب 141 دابا", "ar": "مستعجل — اتصل بـ141 الآن", "fr": "Urgent — appelez le 141 maintenant"},
}

_next_unit_lock = threading.Lock()
_engine_singleton = None


def urgency_color(raw: str | None, crisis: bool = False) -> str:
    if crisis:
        return "RED"
    return URGENCY_COLORS.get(raw or "SELF_CARE", "GREEN")


class SahabotEngine:
    """Analyse un message patient et retourne un JSON structure a l'application."""

    def __init__(self):
        self.agent = MedicalAgent()
        self.lexicon = get_lexicon()
        # chat_id (web) -> session id du moteur
        self.chat_index: dict[str, str] = {}
        self.summaries: dict[str, str] = {}

    # ---------------- sessions ----------------
    def start_session(self, user: dict, mode: str = "text", lang: str | None = None,
                      chat_id: str | None = None) -> dict:
        payload = {
            "name": user.get("full_name") or user.get("name") or "Patient",
            "city": user.get("city"),
            "age": user.get("age"),
            "sex": user.get("sex"),
            "mode": mode,
        }
        if lang:
            payload["lang"] = lang
        session = self.agent.create_session(payload)
        if chat_id:
            self.chat_index[chat_id] = session.id
        return {
            "session_id": session.id,
            "dossier_number": session.dossier_number,
        }

    def get(self, session_id: str):
        return self.agent.get(session_id)

    # ---------------- analyse ----------------
    def analyze(self, text: str, session_id: str | None = None,
                mode: str = "text", lang: str | None = None) -> dict:
        """Point d'entree unique : message -> JSON structure."""
        session = self.agent.get(session_id) if session_id else None
        if session is None:
            session = self.agent.create_session({"mode": mode})
        payload = self.agent.handle_turn(session, text)
        language = payload.get("language") or lang or detect_language(text)
        crisis = "crisis" in (payload.get("mh_flags") or [])
        color = urgency_color(payload.get("urgency"), crisis)
        follow_up = self._extract_followup(payload)
        summary = self.summarize(session, language)
        detected = [
            {
                "id": d["id"],
                "label_fr": d["label"].get("fr", d["id"]),
                "label_ar": d["label"].get("ar", d["id"]),
                # expression EXACTE (darija/fr/ar) que le patient a ecrite ->
                # sert au "traducteur" cote medecin (paroles -> terme clinique)
                "expression": d.get("expression_matched"),
            }
            for d in payload.get("detected_symptoms", [])
        ]
        mental = []
        for fid in payload.get("mh_flags", []):
            dis = self.lexicon.mh.get(fid) or {}
            label = dis.get("label", {})
            mental.append({
                "id": fid,
                "label_fr": label.get("fr", fid) if fid != "crisis" else "Crise psychique",
                "label_ar": label.get("ar", fid) if fid != "crisis" else "أزمة نفسية",
                "dsm_code": dis.get("dsm_code"),
            })
        advice = list(session.advice_given or [])
        if crisis:
            advice = ["Appelez le 141 maintenant ou allez au service d'urgence le plus proche."]
        return {
            "session_id": session.id,
            "dossier_number": session.dossier_number,
            "language": language,
            "detected_symptoms": detected,
            "mental_flags": mental,
            "crisis": crisis,
            "urgency": color,
            "urgency_fr": URGENCY_FR.get(color, ""),
            "urgency_ui": (URGENCY_UI.get(color, {})).get(language) or URGENCY_FR.get(color, ""),
            "follow_up_question": follow_up,
            "summary": summary,
            "phase": payload.get("phase"),
            "duration": payload.get("duration"),
            "reply": payload.get("reply", ""),
            "speak": payload.get("speak", payload.get("reply", "")),
            "advice": advice,
            "recommended_specialties": payload.get("recommended_specialties", []),
        }

    # ---------------- resume ----------------
    def summarize(self, session, lang: str = "fr") -> str:
        user_lines = [m["text"] for m in session.transcript if m["role"] == "user"]
        if not user_lines:
            return ""
        base = " | ".join(user_lines[-6:])
        return base

    def summary_for_doctor(self, session, lang: str = "fr") -> str:
        """Resume clinique court (genere, deterministe) pour le rapport."""
        parts = []
        if session.symptoms:
            names = []
            for sid in session.symptoms:
                sym = self.agent.kb.get(sid)
                label = (sym or {}).get("label", {})
                names.append(label.get(lang) or label.get("fr") or sid)
            parts.append("Symptomes detectes : " + ", ".join(names))
        if session.duration:
            parts.append(f"Duree rapportee : {session.duration['value']} {session.duration['unit']}")
        if session.mh_flags:
            mh_names = []
            for fid in session.mh_flags:
                if fid == "crisis":
                    mh_names.append("crise psychique (priorite)")
                    continue
                dis = self.lexicon.mh.get(fid) or {}
                label = dis.get("label", {})
                mh_names.append(label.get(lang) or label.get("fr") or fid)
            parts.append("Ecran sante mentale : " + ", ".join(mh_names))
        parts.append("Propos du patient : " + (self.summarize(session, lang) or "N/A"))
        return "\n".join(parts)

    # ---------------- helpers ----------------
    @staticmethod
    def _extract_followup(payload: dict) -> str | None:
        if payload.get("phase") not in ("followups", "mh_screening"):
            return None
        lines = [l.strip() for l in (payload.get("reply") or "").splitlines() if l.strip()]
        for line in reversed(lines):
            if "\u061f" in line or "?" in line:
                return line
        return lines[-1] if lines else None

    def doctors(self, city: str | None = None, specialties: list[str] | None = None):
        return self.agent.doctors.find(city=city, specialties=specialties)

    def emergency_numbers(self) -> list[dict]:
        return self.agent.emergency.numbers


def get_engine() -> SahabotEngine:
    global _engine_singleton
    with _next_unit_lock:
        if _engine_singleton is None:
            _engine_singleton = SahabotEngine()
        return _engine_singleton


if __name__ == "__main__":
    eng = get_engine()
    sid = eng.start_session({"full_name": "Demo", "city": "Casablanca"})["session_id"]
    for msg in ["راسي كيوجعني", "من يومين", "لا", "كنحس براسي خانق"]:
        out = eng.analyze(msg, sid, lang="darija")
        print(json.dumps(out, ensure_ascii=False, indent=1)[:600])
        print("---")
