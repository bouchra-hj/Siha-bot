"""Tests du module sante mentale (selection DSM-5) : crise, ecranage, flux agent, API."""
import pytest
from fastapi.testclient import TestClient

from app.core.mental_health import MentalHealthScreening
from app.dialogue.agent import MedicalAgent
from app.main import app
from app.reports.generator import build_report


@pytest.fixture(scope="module")
def mh():
    return MentalHealthScreening()


@pytest.fixture(scope="module")
def agent():
    return MedicalAgent()


# ---------- Ecranage (MentalHealthScreening) ----------

def test_crisis_darija(mh):
    assert mh.is_crisis("بغيت نموت") is True
    assert mh.is_crisis("بغيت نقتل راسي") is True
    assert mh.is_crisis("راسي كيوجعني") is False


def test_crisis_fr(mh):
    assert mh.is_crisis("je veux mourir") is True
    assert mh.is_crisis("je pense au suicide") is True
    assert mh.is_crisis("j'ai mal a la tete") is False


def test_crisis_reply_contains_numbers(mh):
    reply = mh.crisis_reply("darija")
    assert "150" in reply


def test_screen_darija_depression(mh):
    assert "mh_depression" in mh.screen_text("كنحس براسي خانق")


def test_screen_fr_depression(mh):
    assert "mh_depression" in mh.screen_text("je me sens deprime")


def test_screen_ar_anxiety(mh):
    assert "mh_anxiety" in mh.screen_text("أخاف دون سبب")


def test_screen_fr_insomnie(mh):
    assert "mh_insomnie" in mh.screen_text("je n'arrive pas a dormir")


def test_no_false_positive_physical(mh):
    assert mh.screen_text("راسي كيوجعني من يومين") == []
    assert mh.screen_text("عندي وجع في الكرش") == []


def test_reload(mh):
    n = len(mh.disorders)
    mh.reload()
    assert len(mh.disorders) == n


# ---------- Flux agent ----------

def test_agent_crisis_flow(agent):
    s = agent.create_session({"name": "Karim", "city": "Casablanca", "mode": "text"})
    r = agent.handle_turn(s, "بغيت نموت")
    assert r["phase"] == "mh_crisis"
    assert "crisis" in r["mh_flags"]
    assert "150" in r["reply"]


def test_agent_mh_screening_flow(agent):
    s = agent.create_session({"name": "Salma", "city": "Rabat", "mode": "text"})
    r1 = agent.handle_turn(s, "كنحس براسي خانق")
    assert r1["phase"] == "mh_screening"
    assert "mh_depression" in r1["mh_flags"]
    # arborescence : la 1ere question demande la CAUSE (comme un medecin)
    assert ("حاجة" in r1["reply"]) or ("سبب" in r1["reply"])
    r = r1
    answers = ["مشاكل فالفامي", "أسبوعين أو أكثر", "ما كنرقدش", "الشهية نقصت",
               "لا، ما بقاو كيعجبوني", "كنقعد فالفراش", "التتركيز كتطيح", "أي", "صافي"]
    for a in answers:
        if r["phase"] == "briefed":
            break
        r = agent.handle_turn(s, a)
    assert r["phase"] == "briefed"
    assert "mh_depression" in r["mh_flags"]
    # destigma + orientation psychiatre dans la reponse finale
    assert ("جنين" in r["reply"]) or ("psychiatre" in r["reply"])
    assert "psychiatre" in r["recommended_specialties"]


def test_agent_trees_for_5_more_disorders(agent):
    """V8 : panic, phobie sociale, insomnie, TOC et PTSD ont chacun leur
    arborescence contextuelle (pas les questions statiques)."""
    cases = [
        ("حيّل لي بلي غادي نموت فجأة", "mh_panic"),
        ("كنخاف نهضر قدام الناس", "mh_phobie_sociale"),
        ("ما كنرقدش كل ليلة", "mh_insomnie"),
        ("كنغسل يدّي مرات وكثر", "mh_toc"),
        ("ذكريات ديال الحادثة كترجع ليا", "mh_ptsd"),
    ]
    for text, flag in cases:
        s = agent.create_session({"name": "Test", "mode": "text"})
        agent.handle_turn(s, text)
        assert s.tree_flag == flag, f"{text} devrait lancer l'arbre {flag}"
        # la 2e question depend de la reponse (arbre avance, pas statique)
        r2 = agent.handle_turn(s, "أي")
        assert r2["phase"] == "mh_screening"


def test_agent_multitheme_reply(agent):
    """V6 : une reponse contenant PLUSIEURS sujets (famille + violence +
    travail + sommeil) declenche une question de relance par theme, en
    commencant par la securite (violence), puis la chaine reprend et SAUTE
    les noeuds deja couverts."""
    s = agent.create_session({"name": "Nadia", "city": "Oujda", "mode": "text"})
    agent.handle_turn(s, "كنحس براسي خانق")
    r2 = agent.handle_turn(s, "عندي مشكل عائلي وضربت معايا وخسّرت الخدمة ديالي وما كنرقدش")
    # theme securitaire pose en premier
    assert "ضرب" in r2["reply"]
    r3 = agent.handle_turn(s, "ايه راه كيوقع دابا بصح")
    # 2e theme mis en file : sommeil deja annonce par le patient
    assert "رق" in r3["reply"]
    r4 = agent.handle_turn(s, "صافي مشاكل الفامي مازال مستمرين")
    # la chaine reprend sur le theme familial
    assert("فالفامي" in r4["reply"]) or ("مشكل" in r4["reply"])
    assert s.tree_covered, "themes reccoltes attendus"
    assert "violence" in s.tree_covered
    # le theme sommeil ne doit JAMAIS etre reposé par la chaine principale
    agent.handle_turn(s, "اعوام")
    assert "sommeil" in s.tree_covered


def test_agent_mh_referral_specialties(agent):
    s = agent.create_session({"name": "Hind", "mode": "text"})
    r = agent.handle_turn(s, "كنخاف نهضر قدام الناس")
    assert "psychologue" in r["recommended_specialties"] or "psychiatre" in r["recommended_specialties"]


def test_report_with_mh_section(agent):
    s = agent.create_session({"name": "Youssef", "city": "Casablanca", "mode": "text"})
    agent.handle_turn(s, "كنحس براسي خانق")
    agent.handle_turn(s, "اه")
    agent.handle_turn(s, "اه")
    rep = build_report(s, agent.kb, agent.mh)
    assert rep["mental_health"], "section sante mentale attendue"
    assert any(m["id"] == "mh_depression" for m in rep["mental_health"])
    assert rep["destination"] == "psychiatre" or "psychiatre" in rep["destination"]
    assert "Sante mentale" in rep["markdown"]


def test_report_without_mh_unchanged(agent):
    s = agent.create_session({"name": "Amine", "city": "Casablanca", "mode": "text"})
    agent.handle_turn(s, "راسي كيوجعني من يومين")
    agent.handle_turn(s, "لا")
    agent.handle_turn(s, "لا")
    rep = build_report(s, agent.kb, agent.mh)
    assert rep["mental_health"] == []
    assert rep["destination"] != "psychiatre"


# ---------- API ----------

client = TestClient(app)


def test_api_mental_analyze_non_crisis():
    r = client.post("/mental/analyze", json={"text": "كنحس براسي خانق"})
    assert r.status_code == 200
    body = r.json()
    assert body["crisis"] is False
    assert "mh_depression" in body["flags"]
    top = body["disorders"][0]
    assert top["dsm_code"].startswith("F")
    assert top["referral"] in ("psychiatre", "psychologue")
    assert top["screening_questions"]


def test_api_mental_analyze_crisis():
    r = client.post("/mental/analyze", json={"text": "بغيت نموت"})
    assert r.status_code == 200
    body = r.json()
    assert body["crisis"] is True
    assert "150" in (body.get("speak") or "")


def test_api_nlu_includes_mental_flags():
    r = client.post("/nlu/analyze", json={"text": "كنحس براسي خانق"})
    assert r.status_code == 200
    body = r.json()
    assert "mh_depression" in body["mental_flags"]
    assert body["mental_crisis"] is False


def test_api_health_includes_mental_disorders():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mental_disorders"] >= 10
