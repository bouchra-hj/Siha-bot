# -*- coding: utf-8 -*-
"""Inscription medecin : /register?role=doctor cree un vrai compte medecin
avec specialite, essai 14 jours et acces au dashboard."""
from fastapi.testclient import TestClient  # noqa: F401  (app est Flask; client Flask ci-dessous)

import importlib.util
import pathlib
import sys

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("saha_web", str(_ROOT / "app.py"))
saha_web = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(saha_web)

client = saha_web.app.test_client()


def test_register_doctor_form_shows_specialty():
    r = client.get("/register?role=doctor")
    assert r.status_code == 200
    html = r.data.decode()
    assert "specialty" in html
    assert "psychiatre" in html
    assert "psychologue" in html


def test_register_doctor_end_to_end():
    c = saha_web.app.test_client()
    r = c.post("/register?role=doctor", data={
        "role": "doctor", "full_name": "Dr Karim Sabri",
        "username": "dr.inscription.test", "password": "secret123",
        "specialty": "psychiatre", "city": "Oujda"}, follow_redirects=False)
    assert r.status_code == 302
    assert "/doctor" in r.headers["Location"]
    doc = saha_web.USERS_DOCTORS.get("dr.inscription.test")
    assert doc is not None, "compte medecin cree"
    assert doc["specialty"] == "psychiatre"
    assert doc["subscription"]["status"] == "trial"
    # connexion avec le nouveau compte
    c2 = saha_web.app.test_client()
    r = c2.post("/login", data={"role": "doctor", "username": "dr.inscription.test",
                                "password": "secret123"}, follow_redirects=False)
    assert r.status_code == 302 and "/doctor" in r.headers["Location"]
    # lien medecin depuis la page de connexion
    c3 = saha_web.app.test_client()
    html = c3.get("/login").data.decode()
    assert "role=doctor" in html


def test_register_patient_unchanged():
    c = saha_web.app.test_client()
    r = c.post("/register", data={
        "full_name": "Salma Test", "username": "salma.inscription.test",
        "password": "secret123", "city": "Oujda", "age": "30", "sex": "F",
        "language": "darija"}, follow_redirects=False)
    assert r.status_code == 302
    assert "/app" in r.headers["Location"]
    p = saha_web.USERS_PATIENTS.get("salma.inscription.test")
    assert p is not None and p["linked_doctor"] == "DR-DEMO-001"


def test_registered_doctor_appears_in_annuaire():
    """Un medecin REEL (compte inscrit) devient trouvable par un patient
de la meme ville dans /app/doctors."""
    c = saha_web.app.test_client()
    r = c.post("/register?role=doctor", data={
        "role": "doctor", "full_name": "Dr Nadia Benali",
        "username": "dr.annuaire.test", "password": "secret123",
        "specialty": "psychiatre", "city": "Oujda"}, follow_redirects=False)
    assert r.status_code == 302
    # patient inscrit dans la meme ville
    c.post("/register", data={
        "full_name": "Yassine Test", "username": "yassine.annuaire.test",
        "password": "secret123", "city": "Oujda", "age": "28", "sex": "M",
        "language": "darija"}, follow_redirects=True)
    html = c.get("/app/doctors").data.decode()
    assert "Dr Nadia Benali" in html, "le medecin inscrit apparait dans l'annuaire"
