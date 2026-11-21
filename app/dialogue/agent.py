import uuid

from ..core.detector import SymptomDetector
from ..core.normalize import normalize_text
from ..core.emergency import EmergencyService
from ..core.mental_health import MentalHealthScreening
import types

from ..core.language import detect_language
from ..core.triage import compute_urgency
from ..knowledge.doctors import DoctorDirectory
from ..knowledge.kb import KnowledgeBase
from .replies import localized, template
from .session import Session, new_dossier_number
from .tree import DialogueTrees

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
        self.mh = MentalHealthScreening(emergency=self.emergency)
        self.detector = SymptomDetector(self.kb.symptoms)
        self.trees = DialogueTrees()
        self.sessions: dict[str, Session] = {}

    def reload_knowledge(self):
        self.kb.reload()
        self.emergency = EmergencyService()
        self.doctors.reload()
        self.mh.reload()
        self.trees.reload()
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
        if session.tree_flag:
            # pendant l'arborescence, on garde la langue choisie au debut
            # (une reponse en arabe litteral re-detecterait "ar" et ferait
            # osciller le dialogue darija -> ar)
            lang = session.lang
        else:
            session.lang = lang

        analysis = self.detector.analyze(text, lang)
        for sid in analysis.symptoms:
            session.add_symptom(sid)
        if analysis.severity == "SEVERE":
            session.severity = "SEVERE"
        if analysis.duration:
            session.duration = analysis.duration

        emergency_flag = self.emergency.triggered(text, analysis.symptoms)
        urgency, reasons = self._session_urgency(session, analysis, emergency_flag)
        session.urgency, session.urgency_reasons = urgency, reasons

        # --- Sante mentale : detection en priorite de crise ---
        mh_flags = self.mh.screen_text(text)
        for fid in mh_flags:
            if fid not in session.mh_flags:
                session.mh_flags.append(fid)

        if self.mh.is_crisis(text):
            session.mh_flags = [f for f in session.mh_flags if f != "crisis"]
            session.mh_flags.insert(0, "crisis")
            session.phase = "mh_crisis"
            reply = self.mh.crisis_reply(lang)
        elif emergency_flag or urgency == "EMERGENCY":
            session.emergency = emergency_flag or {"reason": "triage", "numbers": self.emergency.numbers}
            session.phase = "emergency"
            reply = self._final_reply(session, lang, "EMERGENCY")
        elif session.phase == "mh_screening":
            if session.tree_flag:
                nxt, reply = self._tree_advance(session, lang)
                if nxt is None:
                    session.tree_flag = None
                    session.mh_done = True
                    reply = self._final_reply(session, lang, urgency)
                    session.phase = "briefed"
            elif session.followups:
                reply = self._next_followup(session)
            else:
                session.mh_done = True
                reply = self._final_reply(session, lang, urgency)
                session.phase = "briefed"
        elif _is_stop_message(text):
            session.mh_done = True
            if session.symptoms or session.mh_flags:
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
                elif mh_flags and not session.mh_done:
                    session.phase = "mh_screening"
                    reply = self._start_mh_screening(session, lang)
                elif analysis.duration or analysis.severity != "NORMAL":
                    reply = template(lang, "unknown")
                else:
                    reply = template(lang, "ask_open")
            elif session.followups:
                reply = self._next_followup(session)
            elif mh_flags and not session.mh_done:
                session.phase = "mh_screening"
                reply = self._start_mh_screening(session, lang)
            else:
                reply = self._final_reply(session, lang, urgency)
                session.phase = "briefed"
        elif mh_flags and not session.mh_done:
            session.phase = "mh_screening"
            reply = self._start_mh_screening(session, lang)
        else:
            reply = self._final_reply(session, lang, urgency)
            session.phase = "briefed"

        session.add_agent_message(reply)
        session.last_reply = reply
        return self.turn_payload(session, reply, lang, analysis)

    def _start_mh_screening(self, session: Session, lang: str) -> str:
        fid = next((f for f in session.mh_flags if f != "crisis"), None)
        if fid is None:
            session.mh_done = True
            return self._final_reply(session, lang, session.urgency or "SELF_CARE")
        dis = self.mh.get(fid) or {}
        if self.trees.has(fid):
            # arborescence contextuelle : la question suivante depend de la reponse
            session.tree_flag, session.tree_node = fid, self.trees.start(fid)
            node = self.trees.node(fid, session.tree_node)
            return self.trees.localized(node, lang)
        session.followups = list(dis.get("screening_questions", []))
        intro = template(lang, "mh_intro")
        return intro + "\n" + self._next_followup(session)

    THEME_BRIDGES = {
        "darija": "قبل ما نكمل، سولت وحدة خرى على داكشي اللي حكيتي عليه :",
        "fr": "Avant de continuer, une question sur ce que vous venez de dire :",
        "ar": "قبل أن أتابع، سؤال على ما ذكرته :",
    }

    def _tree_advance(self, session: Session, lang: str) -> tuple[str | None, str]:
        """Arbre actif, AVEC file de themes : le patient melange souvent
        plusieurs sujets dans une reponse ("مشكل عائلي وضربت معايا وخسّرت
        الخدمة وما كنرقدش"). Chaque theme libre est recolte, mis en file,
        puis pose un par un AVANT de faire avancer la chaine principale.
        Retour : (next_id ou None si arbre termine, question/reponse)."""
        answer = next((m["text"] for m in reversed(session.transcript) if m["role"] == "user"), "")

        # (a) themes libres detectes dans CETTE reponse -> file d'attente
        already = list(session.tree_covered) + [p["topic"] for p in session.tree_pending]
        for topic in self.trees.scan_topics(answer, already):
            session.tree_pending.append({"topic": topic, "q": self.trees.topic_question(topic, lang)})

        # (b) reponse adressee a un noeud -> on route la chaine une seule fois
        if session.tree_await == "node":
            nxt, ack = self.trees.route(session.tree_flag, session.tree_node, answer, lang)
            session.tree_next = {"id": nxt, "ack": ack}

        # (c) themes en attente : on pose UNE question de relance, la chaine attend
        if session.tree_pending:
            thread = session.tree_pending.pop(0)
            session.tree_covered.append(thread["topic"])
            session.tree_await = "pending"
            bridge = self.THEME_BRIDGES.get(lang) or self.THEME_BRIDGES["darija"]
            return session.tree_flag or "pending_theme", bridge + "\n" + thread["q"]

        # (d) chaine principale : avancer, en sautant les noeuds deja couverts
        step = session.tree_next or {"id": None, "ack": ""}
        node_id, ack = step.get("id"), step.get("ack", "")
        skips = 0
        while node_id is not None:
            topic = self.trees.topic_of(session.tree_flag, node_id)
            if topic and topic in session.tree_covered and skips < 3:
                node_id = self.trees.default_next(session.tree_flag, node_id)
                skips += 1
                continue
            break
        if node_id is None:
            return None, ""
        session.tree_node = node_id
        if topic and topic not in session.tree_covered:
            session.tree_covered.append(topic)
        node = self.trees.node(session.tree_flag, node_id)
        q = self.trees.localized(node, lang)
        session.tree_await = "node"
        return node_id, (ack + "\n" + q if ack else q)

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

        if session.mh_flags:
            lines.append(template(lang, "mh_destigma"))
            for fid in [f for f in session.mh_flags if f != "crisis"][:2]:
                dis = self.mh.get(fid) or {}
                adv = dis.get("advice", {})
                items = adv.get(lang) or adv.get("darija") or adv.get("fr") or adv.get("ar") or []
                if items:
                    lines.append("• " + " \u2022 ".join(list(dict.fromkeys(items))[:2]))
                ref = dis.get("referral")
                if ref == "psychiatre":
                    lines.append(template(lang, "mh_referral_psychiatre").format(dossier=session.dossier_number))
                elif ref == "psychologue":
                    lines.append(template(lang, "mh_referral_psychologue").format(dossier=session.dossier_number))
            if "crisis" in session.mh_flags:
                lines.append(self.mh.crisis_reply(lang))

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
        for fid in session.mh_flags:
            if fid == "crisis":
                if "psychiatre" not in specs:
                    specs.append("psychiatre")
                continue
            dis = self.mh.get(fid) or {}
            for s in dis.get("specialties", []) or [dis.get("referral", "psychiatre")]:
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
            "mh_flags": list(session.mh_flags),
            "recommended_specialties": self._recommended_specialties(session),
            "reply": reply,
            "speak": reply,
            "transcript": session.transcript,
        }
