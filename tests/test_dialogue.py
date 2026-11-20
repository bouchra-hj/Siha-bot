import pytest

from app.dialogue.agent import MedicalAgent
from app.reports.generator import build_report


@pytest.fixture(scope="module")
def agent():
    return MedicalAgent()


def test_scenario_darija(agent):
    s = agent.create_session({"name": "Fatiha", "city": "Casablanca", "age": "30", "sex": "F", "mode": "text"})
    r1 = agent.handle_turn(s, "راسي كيوجعني")
    assert r1["phase"] == "followups"
    assert "الدوخة" in r1["reply"]
    r2 = agent.handle_turn(s, "راسي واجعني بزاف كنحس بالدوخة")
    assert "cephalalgia" in [d["id"] for d in r2["detected_symptoms"]]
    assert "dizziness" in [d["id"] for d in r2["detected_symptoms"]]
    assert "تاكّل" in r2["reply"] or "كل" in r2["reply"]
    seq = [agent.handle_turn(s, q)["reply"] for q in ["منذ أسبوع", "لا", "لا"]]
    r_last = agent.handle_turn(s, "لا، غير هادشي")
    assert r_last["phase"] == "briefed"
    assert r_last["urgency"] in ("CONSULT", "CONSULT_URGENT")
    assert r_last["dossier_number"].startswith("DOS-")
    payload = r_last


def test_scenario_french(agent):
    s = agent.create_session({"full_name": "Jean", "city": "Rabat", "mode": "text", "lang": "fr"})
    r1 = agent.handle_turn(s, "J'ai mal au ventre")
    assert "douleur" in r1["reply"].lower() or "ventre" in r1["reply"].lower() or "ou" in r1["reply"].lower()
    agent.handle_turn(s, "depuis 3 jours")
    agent.handle_turn(s, "non")
    r4 = agent.handle_turn(s, "non c'est tout")
    assert r4["phase"] == "briefed"
    assert "Rapport" in r4["reply"] or "rapport" in r4["reply"]


def test_emergency_flow(agent):
    s = agent.create_session({"name": "Ali", "city": "Fès", "mode": "call"})
    r = agent.handle_turn(s, "عندي شد قوي في الصدر وما كنتنفسش مزيان")
    assert r["urgency"] == "EMERGENCY"
    assert "150" in r["reply"]
    nums = [n["number"] for n in r["emergency"]["numbers"]]
    assert "150" in nums and "19" in nums and "177" in nums


def test_report(agent):
    s = agent.create_session({"name": "Amine", "city": "Casablanca", "mode": "audio_messages"})
    r = agent.handle_turn(s, "كنتتوّج بزاف وكنحس بإسهال")
    agent.handle_turn(s, "منذ يوم")
    agent.handle_turn(s, "لا")
    agent.handle_turn(s, "لا")
    agent.handle_turn(s, "لا")
    rep = build_report(s, agent.kb)
    assert rep["dossier_number"] == s.dossier_number
    assert rep["patient"]["full_name"] == "Amine"
    assert "generaliste" in rep["destination"] or "specialiste" in rep["destination"]
    assert "vomissements" in rep["markdown"] or "Vomissements" in rep["markdown"] or "symptomes" in rep["markdown"].lower()
    assert rep["severity"] == "SEVERE"


def test_specialists_recommended(agent):
    s = agent.create_session({"name": "Sanae", "city": "Marrakech"})
    r = agent.handle_turn(s, "التنفس صعيب عليا")
    assert "pneumologie" in r["recommended_specialties"] or "urgences" in r["recommended_specialties"]


def test_doctors_lookup(agent):
    s = agent.create_session({"name": "Karim", "city": "Casablanca"})
    r = agent.handle_turn(s, "الركبة توجعني من شهر")
    agent.handle_turn(s, "منذ شهر مع الحركة")
    agent.handle_turn(s, "لا")
    agent.handle_turn(s, "لا")
    r5 = agent.handle_turn(s, "لا")
    text = r5["reply"]
    assert "Casablanca" in text or "مقترحين" in text or "قاعدة البيانات" in text
