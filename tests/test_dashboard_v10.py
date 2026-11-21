# -*- coding: utf-8 -*-
"""V10 dashboard medecin : brief 30s, traducteur darija->termes cliniques,
echelles PHQ-9 / GAD-7 remplies par la conversation, cloche d'alertes,
agenda intelligent trie par urgence."""
import importlib.util
import pathlib

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("saha_web_v10", str(_ROOT / "app.py"))
saha_web = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(saha_web)

from app.knowledge.scales import compute_scales  # noqa: E402


def test_scales_compute_units():
    ev = [{"text": "ما كنرقدش", "terms": ["mh_insomnie"]}]
    out = compute_scales(ev, {"value": 1, "unit": "mois"}, crisis=False)
    assert out["phq9"]["items"][3] == 2, "insomnie chronique -> PHQ-9 item sommeil"
    assert out["phq9"]["total"] == 2
    assert out["phq9"]["category"] == "Minimale"  # 2 points -> seuil 0-4
    # chronique + plusieurs items -> categorie superieure
    ev2 = [{"text": "t", "terms": ["mh_insomnie", "fatigue", "appetite_loss", "mh_depression"]}]
    out4 = compute_scales(ev2, {"value": 3, "unit": "semaines"}, False)
    assert out4["phq9"]["total"] >= 8 and out4["phq9"]["category"] in ("Legere", "Moderee")
    # crise -> item 9 a 3
    out2 = compute_scales(ev, None, crisis=True)
    assert out2["phq9"]["items"][9] == 3
    # evidences vides -> totaux a zero, severite minimale
    out3 = compute_scales([], None, False)
    assert out3["phq9"]["total"] == 0 and out3["phq9"]["category"] == "Minimale"
    assert out3["estimation"] is True


def test_patient_chat_builds_evidence_and_scales():
    c = saha_web.app.test_client()
    saha_web.STATE.pop("amine", None)
    assert c.post("/login", data={"username": "amine", "password": "demo1234",
                                  "role": "patient"}).status_code in (302, 303)
    r = c.post("/api/chat", json={"text": "ما كنرقدش كل ليلة"})
    assert r.status_code == 200
    st = saha_web.STATE["amine"]
    assert st["evidence"], "extrait patient enregistre comme evidence"
    assert st["scales"] is not None and st["scales"]["estimation"]
    assert st["scales_history"], "historique des echelles initialise"
    # le meme jour on ne duplique pas l'entree d'historique
    n = len(st["scales_history"])
    c.post("/api/chat", json={"text": "guete"})
    assert len(st["scales_history"]) == n


def test_doctor_bell_agenda_and_brief():
    c = saha_web.app.test_client()
    assert c.post("/login", data={"username": "dr.amrani", "password": "demo1234",
                                  "role": "doctor"}).status_code in (302, 303)
    # agenda intelligent : page trie par urgence avec creneaux proposes
    r = c.get("/doctor/agenda")
    assert r.status_code == 200
    html = r.data.decode()
    assert "Salma Kabbaj" in html  # patient demo RED du DR-DEMO-001
    # fiche patient : brief 30 secondes + echelles + (traducteur si evidence)
    c.get("/lang/fr")
    htmlP = c.get("/doctor/patient/P-101").data.decode()
    assert "PHQ-9" in htmlP
    assert "Brief avant consultation" in htmlP
    # cloche des alertes presente dans la nav medecin (badge avec compteur)
    htmlD = c.get("/doctor").data.decode()
    assert "bell" in htmlD and "badge" in htmlD
