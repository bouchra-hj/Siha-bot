from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .core.language import detect_language
from .core.triage import compute_urgency
from .dialogue.agent import MedicalAgent
from .dialogue.replies import template
from .knowledge.doctors import DoctorDirectory
from .reports.generator import build_report

app = FastAPI(
    title="Tabib AI - moteur medico-intelligent (darija / arabe / francais)",
    description=(
        "Analyse des messages en darija, arabe et francais, detection des symptomes, "
        "dialogue medical, triage d'urgence, annuaire de medecins et rapport destine au medecin. "
        "Le mode (texte, appel vocal, messages vocaux) est gere par l'application cliente via ASR/TTS ; "
        "cette API reste texte-entrant / texte-sortant."
    ),
    version="0.3.0",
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
        "detections": [
            {"id": d.symptom_id, "expression": d.expression, "negated": d.negated}
            for d in analysis.detections
        ],
        "severity": analysis.severity,
        "duration": analysis.duration,
        "urgency": urgency,
        "urgency_reasons": reasons,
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
    return build_report(session, agent.kb)


@app.get("/doctors")
def doctors(city: str | None = None, specialty: str | None = None):
    directory = DoctorDirectory()
    return {
        "count": 0,
        "items": directory.find(city=city, specialties=[specialty] if specialty else None),
    }


@app.post("/knowledge/reload")
def reload_knowledge():
    agent.reload_knowledge()
    return {"status": "reloaded", "symptoms": len(agent.kb.symptoms)}
