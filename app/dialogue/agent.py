import uuid

from ..core.detector import SymptomDetector
from ..core.normalize import normalize_text
from ..core.emergency import EmergencyService
import types

from ..core.language import detect_language
from ..core.triage import compute_urgency
from ..knowledge.doctors import DoctorDirectory
from ..knowledge.kb import KnowledgeBase
from .replies import localized, template
from .session import Session, new_dossier_number

STOP_TOKENS = {"لا", "لالا", "لا لا", "صافي", "safi", "non", "no", "walou", "walo", "rien",
               "nothing", "ماشي", "كان كل", "هادشي كامل", "c est tout", "cst tout", "غير هادشي",
               "غير هادشي", "ghir hadchi", "ghir hadshi"}

STOP_TOKENS.add("c est tout")


def _is_stop_message(text: str) -> bool:
    toks = set(normalize_text(text).split())
    if not toks:
        return False
    return toks <= STOP_TOKENS


GENERIC_FOLLOWUPS = [
    {
        "darija": "منذ شحال هاد الأعراض بداو ليك؟",
        "ar": "منذ متى بدأت هذه الأعراض؟",
        "fr": "Depuis combien de temps avez-vous ces symptomes ?",
    },
    {
        "darija": "واش كتاخد شي دواء (علاج) دابا؟",
        "ar": "هل تأخذ دواءً حاليا؟",
        "fr": "Prenez-vous un traitement en ce moment ?",
    },
    {
        "darija": "واش كاينين أعراض أخرى؟",
        "ar": "هل هناك أعراض أخرى؟",
        "fr": "Avez-vous d'autres symptomes ?",
    },
]


class MedicalAgent:
    def __init__(self, kb: KnowledgeBase | None = None,
                 emergency: EmergencyService | None = None,
                 doctors: DoctorDirectory | None = None):
        self.kb = kb or KnowledgeBase()
        self.emergency = emergency or EmergencyService()
        self.doctors = doctors or DoctorDirectory()
        self.detector = SymptomDetector(self.kb.symptoms)
        self.sessions: dict[str, Session] = {}

    def reload_knowledge(self):
        self.kb.reload()
        self.emergency = EmergencyService()
        self.doctors.reload()
        self.detector = SymptomDetector(self.kb.symptoms)

    def create_session(self, payload: dict) -> Session:
        sid = payload.get("session_id") or f"SES-{uuid.uuid4().hex[:12].upper()}"
        speaker = {
            "name": payload.get("name") or payload.get("full_name") or "utilisateur",
            "city": payload.get("city"),
            "age": payload.get("age"),
            "sex": payload.get("sex"),
        }
        session = Session(
            id=sid,
            dossier_number=new_dossier_number(),
            speaker=speaker,
            mode=payload.get("mode", "text"),
            lang=payload.get("lang", "darija"),
        )
        self.sessions[sid] = session
        return session

    def get(self, session_id: str) -> Session | None:
        return self.sessions.get(session_id)

    def handle_turn(self, session: Session, text: str) -> dict:
        session.add_user_message(text)
        lang = detect_language(text)
        session.lang = lang

        analysis = self.detector.analyze(text, lang)
        for sid in analysis.symptoms:
            session.add_symptom(sid)
        if analysis.severity == "SEVERE":
            session.severity = "SEVERE"
        if analysis.duration:
            session.duration = analysis.duration

        if analysis.severity == "SEVERE":
            session.severity = "SEVERE"
        emergency_flag = self.emergency.triggered(text, analysis.symptoms)
        urgency, reasons = self._session_urgency(session, analysis, emergency_flag)
        session.urgency, session.urgency_reasons = urgency, reasons

        if emergency_flag or urgency == "EMERGENCY":
            session.emergency = emergency_flag or {"reason": "triage", "numbers": self.emergency.numbers}
            session.phase = "emergency"
            reply = self._final_reply(session, lang, "EMERGENCY")
        elif _is_stop_message(text):
            if session.symptoms:
                session.followups = []
                reply = self._final_reply(session, lang, urgency)
                session.phase = "briefed"
            else:
                reply = template(lang, "ask_open")
        elif session.phase in ("greeting", "followups"):
            if session.phase == "greeting":
                if analysis.symptoms:
                    session.phase = "followups"
                    self._queue_followups(session)
                    reply = self._next_followup(session)
                elif analysis.duration or analysis.severity != "NORMAL":
                    reply = template(lang, "unknown")
                else:
                    reply = template(lang, "ask_open")
            elif session.followups:
                reply = self._next_followup(session)
            else:
                reply = self._final_reply(session, lang, urgency)
                session.phase = "briefed"
        else:
            reply = self._final_reply(session, lang, urgency)
            session.phase = "briefed"

        session.add_agent_message(reply)
        session.last_reply = reply
        return self.turn_payload(session, reply, lang, analysis)

    def _session_urgency(self, session: Session, analysis, emergency_flag):
        merged = types.SimpleNamespace(
            symptoms=sorted(set(session.symptoms) | set(analysis.symptoms)),
            severity="SEVERE" if session.severity == "SEVERE" else analysis.severity,
        )
        return compute_urgency(self.kb, merged, emergency_flag)

    def _queue_followups(self, session: Session):
        session.followups = []
        for sid in session.symptoms:
            for q in self.kb.get(sid).get("followups", []):
                session.followups.append(q)
        session.followups.extend(GENERIC_FOLLOWUPS)

    def _next_followup(self, session: Session) -> str:
        if session.followups:
            q = session.followups.pop(0)
            return template(session.lang, "ask_followup").format(question=localized(q, session.lang))
        return template(session.lang, "ask_open")

    def _final_reply(self, session: Session, lang: str, urgency: str) -> str:
        lines = []
        detected = session.symptoms
        if detected:
            labels = [self.kb.get(sid).get("label", {}) for sid in detected]
            names = "، ".join(filter(None, (localized(l, lang) for l in labels)))
            if names:
                lines.append(template(lang, "recheck").format(symptoms=names))
        urgency_key = {
            "EMERGENCY": "triage_emergency",
            "CONSULT_URGENT": "triage_consult_urgent",
            "CONSULT": "triage_consult",
            "SELF_CARE": "triage_self_care",
        }.get(urgency, "triage_consult")
        lines.append(template(lang, urgency_key))

        modern, traditional = [], []
        for sid in detected:
            adv = self.kb.get(sid).get("advice", {})
            m = adv.get("modern", {})
            t = adv.get("traditional", {})
            modern += m.get(lang) or m.get("darija") or m.get("fr") or m.get("ar") or []
            traditional += t.get(lang) or t.get("darija") or t.get("fr") or t.get("ar") or []
        modern = list(dict.fromkeys(x for x in modern if x.strip()))
        traditional = list(dict.fromkeys(x for x in traditional if x.strip()))
        if modern:
            lines.append(template(lang, "advice_modern").format(items=" • ".join(modern[:3])))
        if traditional:
            lines.append(template(lang, "advice_traditional").format(items=" • ".join(traditional[:2])))
        session.advice_given = modern[:3]

        if urgency == "EMERGENCY":
            nums = ", ".join(f"{n['number']} ({n['name_fr']})" for n in self.emergency.numbers)
            lines.append(self.emergency.header_text(lang))
            lines.append(template(lang, "emergency_line").format(numbers=nums))

        specialties = self._recommended_specialties(session)
        if session.speaker.get("city") and urgency != "EMERGENCY":
            docs = self.doctors.find(city=session.speaker["city"], specialties=specialties)
            if docs:
                items = " • ".join(
                    f"{d['full_name']} ({d['specialty']}, {d['address']}, {d['phone']})" for d in docs[:3]
                )
                lines.append(template(lang, "doctors_line").format(city=session.speaker["city"], items=items))
            else:
                lines.append(template(lang, "doctors_none").format(city=session.speaker["city"]))

        lines.append(template(lang, "note_doctor"))
        lines.append(template(lang, "report_ready").format(dossier=session.dossier_number))
        return "\n".join(x for x in lines if x.strip())

    def _emergency_reply(self, session: Session, lang: str) -> str:
        nums = ", ".join(f"{n['number']} ({n['name_fr']})" for n in self.emergency.numbers)
        lines = [
            self.emergency.header_text(lang),
            template(lang, "emergency_line").format(numbers=nums),
            template(lang, "note_doctor"),
            template(lang, "report_ready").format(dossier=session.dossier_number),
        ]
        return "\n".join(lines)

    def _recommended_specialties(self, session: Session) -> list[str]:
        specs: list[str] = []
        for sid in session.symptoms:
            for s in self.kb.get(sid).get("specialties", []):
                if s not in specs:
                    specs.append(s)
        return specs or ["generaliste"]

    def turn_payload(self, session: Session, reply: str, lang: str, analysis) -> dict:
        return {
            "session_id": session.id,
            "dossier_number": session.dossier_number,
            "language": lang,
            "mode": session.mode,
            "phase": session.phase,
            "detected_symptoms": [
                {
                    "id": d.symptom_id,
                    "label": self.kb.get(d.symptom_id).get("label", {}),
                    "expression_matched": d.expression,
                    "negated": d.negated,
                }
                for d in analysis.detections
            ],
            "severity": session.severity,
            "duration": session.duration,
            "urgency": session.urgency or ("EMERGENCY" if session.emergency else None),
            "urgency_reasons": session.urgency_reasons,
            "emergency": session.emergency,
            "recommended_specialties": self._recommended_specialties(session),
            "reply": reply,
            "speak": reply,
            "transcript": session.transcript,
        }
