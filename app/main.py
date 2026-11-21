from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .core.language import detect_language
from .core.triage import compute_urgency
from .dialogue.agent import MedicalAgent
from .dialogue.replies import template
from .knowledge.doctors import DoctorDirectory
from .reports.generator import build_report

app = FastAPI(
    title="Siha-bot - moteur medico-intelligent (darija / arabe / francais)",
    description=(
        "Analyse des messages en darija, arabe et francais, detection des symptomes, "
        "dialogue medical, triage d'urgence, sante mentale (selection DSM-5 : ecranage et "
        "orientation psychiatre/psychologue), annuaire de medecins et rapport destine au medecin. "
        "Le mode (texte, appel vocal, messages vocaux) est gere par l'application cliente via ASR/TTS ; "
        "cette API reste texte-entrant / texte-sortant."
    ),
    version="0.4.0",
)

agent = MedicalAgent()


class SessionIn(BaseModel):
    name: str | None = None
    full_name: str | None = None
    city: str | None = None
    age: str | None = None
    sex: str | None = None
    mode: str = Field(default="text", description="text | audio_messages | call")
    lang: str = Field(default="darija", description="darija | ar | fr")


class TurnIn(BaseModel):
    text: str


class AnalyzeIn(BaseModel):
    text: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "knowledge_version": agent.kb.meta.get("version"),
        "symptoms": len(agent.kb.symptoms),
        "mental_disorders": len(agent.mh.disorders),
    }


@app.post("/nlu/analyze")
def analyze(payload: AnalyzeIn):
    lang = detect_language(payload.text)
    analysis = agent.detector.analyze(payload.text, lang)
    emergency_flag = agent.emergency.triggered(payload.text, analysis.symptoms)
    urgency, reasons = compute_urgency(agent.kb, analysis, emergency_flag)
    return {
        "language": lang,
        "symptoms": analysis.symptoms,
        "mental_flags": agent.mh.screen_text(payload.text),
        "mental_crisis": agent.mh.is_crisis(payload.text),
        "detections": [
            {"id": d.symptom_id, "expression": d.expression, "negated": d.negated}
            for d in analysis.detections
        ],
        "severity": analysis.severity,
        "duration": analysis.duration,
        "urgency": urgency,
        "urgency_reasons": reasons,
    }


@app.post("/mental/analyze")
def mental_analyze(payload: AnalyzeIn):
    """Ecranage sante mentale autonome : crise, troubles (selection DSM-5), orientation."""
    lang = detect_language(payload.text)
    crisis = agent.mh.is_crisis(payload.text)
    flags = agent.mh.screen_text(payload.text)
    items = []
    for fid in flags:
        dis = agent.mh.get(fid)
        if dis is None:
            continue
        items.append({
            "id": fid,
            "dsm_code": dis.get("dsm_code"),
            "label": agent.mh.localized(dis.get("label"), lang),
            "what_short": agent.mh.localized(dis.get("what_short"), lang),
            "screening_questions": [
                agent.mh.localized(q, lang) for q in dis.get("screening_questions", [])
            ],
            "advice": [agent.mh.localized(a, lang) for a in dis.get("advice", [])],
            "referral": dis.get("referral"),
            "base_urgency": dis.get("base_urgency"),
        })
    reply = agent.mh.crisis_reply(lang) if crisis else None
    return {
        "language": lang,
        "crisis": crisis,
        "flags": flags,
        "disorders": items,
        "speak": reply,
    }


@app.post("/sessions")
def create_session(payload: SessionIn):
    session = agent.create_session(payload.model_dump())
    greeting = template(session.lang, "greeting").format(name=session.speaker["name"])
    session.add_agent_message(greeting)
    session.last_reply = greeting
    return {
        "session_id": session.id,
        "dossier_number": session.dossier_number,
        "mode": session.mode,
        "greeting": greeting,
        "speak": greeting,
    }


@app.post("/sessions/{session_id}/turn")
def turn(session_id: str, payload: TurnIn):
    session = agent.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session inconnue")
    return agent.handle_turn(session, payload.text)


@app.get("/sessions/{session_id}/report")
def get_report(session_id: str):
    session = agent.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session inconnue")
    return build_report(session, agent.kb, agent.mh)


@app.get("/doctors")
def doctors(city: str | None = None, specialty: str | None = None):
    directory = DoctorDirectory()
    items = directory.find(city=city, specialties=[specialty] if specialty else None)
    return {
        "count": len(items),
        "items": items,
    }


@app.post("/knowledge/reload")
def reload_knowledge():
    agent.reload_knowledge()
    return {"status": "reloaded", "symptoms": len(agent.kb.symptoms)}
