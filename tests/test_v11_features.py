# -*- coding: utf-8 -*-
"""V11 : pack patient + docteur.
- Mode discret (verrou PIN 4 chiffres + alias sans nom complet)
- Plan de securite personnel
- Rappels de traitement (+ accord patient cote docteur)
- Messagerie docteur <-> patient (messages types + reponse)
- Salle d'attente virtuelle (carte sur la page d'accueil)
- Capsules educatives darija + annuaire des structures
- Resume IA de la periode + alerte d'abandon
- Role secretaire (RDV seulement, jamais de donnees medicales)"""
import importlib.util
import pathlib

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("saha_web_v11", str(_ROOT / "app.py"))
saha_web = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(saha_web)


def _st():
    """Etat runtime du patient demo : cree a la demande (comme en prod)."""
    return saha_web.patient_state("amine")


def _login_amine():
    c = saha_web.app.test_client()
    assert c.post("/login", data={"username": "amine", "password": "demo1234",
                                  "role": "patient"}).status_code in (302, 303)
    return c


def _login_doctor():
    c = saha_web.app.test_client()
    assert c.post("/login", data={"username": "dr.amrani", "password": "demo1234",
                                  "role": "doctor"}).status_code in (302, 303)
    return c


def test_mode_discret_pin_lock_flow():
    st = _st()
    backup = {k: st.get(k) for k in ("pin", "alias_mode", "waiting")}
    try:
        c = _login_amine()
        # activer le verrou : code 4 chiffres + alias anti-stigma
        r = c.post("/app/privacy-lock", data={"action": "set", "code": "1234", "alias": "on"})
        assert r.status_code in (302, 303)
        assert st["pin"], "le PIN doit etre enregistre (hache)"
        assert st["alias_mode"] is True
        # mauvais code refuse
        r = c.post("/app/privacy-lock", data={"action": "set", "code": "12a4"})
        assert b"4 chiffres" in r.data
        # nouvel appareil : /app verrouille tant que le code n'est pas tape
        c2 = saha_web.app.test_client()
        c2.post("/login", data={"username": "amine", "password": "demo1234", "role": "patient"})
        r = c2.get("/app")
        assert r.status_code in (302, 303) and "/app/privacy-lock" in r.headers["Location"]
        # bon code -> deverrouille
        r = c2.post("/app/privacy-lock", data={"action": "verify", "code": "1234"})
        assert r.status_code in (302, 303)
        assert c2.get("/app").status_code == 200
        # mauvais code -> ecran neutre avec erreur
        r = c2.post("/app/privacy-lock", data={"action": "verify", "code": "9999"})
        assert r.status_code == 200 and "Code incorrect" in r.data.decode()
        # retirer le verrou
        r = c2.post("/app/privacy-lock", data={"action": "remove", "code": "1234"})
        assert r.status_code in (302, 303)
        assert st["pin"] is None and st["alias_mode"] is False
    finally:
        for k, v in backup.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        saha_web._persist_stores()


def test_safety_plan_persists():
    st = _st()
    backup = st.get("safety_plan")
    try:
        c = _login_amine()
        r = c.post("/app/safety-plan", data={
            "signals": "nemra ma katla3ch f telephone",
            "calming": "respiration 4-7-8",
            "person": "khiti Salma",
            "phone": "0612345678"})
        assert r.status_code in (302, 303)
        plan = st["safety_plan"]
        assert plan["signals"] == "nemra ma katla3ch f telephone"
        assert plan["phone"] == "0612345678"
        # la page reaffiche le plan
        html = c.get("/app/safety-plan").data.decode()
        assert "respiration 4-7-8" in html
    finally:
        if backup is None:
            st.pop("safety_plan", None)
        else:
            st["safety_plan"] = backup
        saha_web._persist_stores()


def test_reminders_add_toggle_and_welcome_card():
    st = _st()
    backup = st.get("reminders")
    try:
        st["reminders"] = []
        c = _login_amine()
        assert c.post("/app/reminders", data={"action": "add", "label": "dwa sba7",
                                              "time": "08:00"}).status_code in (302, 303)
        assert st["reminders"] == [{"label": "dwa sba7", "when": "08:00", "done": False}]
        c.post("/app/reminders", data={"action": "toggle", "i": "0"})
        assert st["reminders"][0]["done"] is True
        c.post("/app/reminders", data={"action": "del", "i": "0"})
        assert st["reminders"] == []
        # rappel non fait -> carte sur la page d'accueil
        st["reminders"] = [{"label": "test", "when": "", "done": False}]
        html = c.get("/app").data.decode()
        assert "تذكير" in html
        # salle d'attente virtuelle visible des que le rapport est partage
        st["waiting"] = {"since": "2024-01-01T00:00:00+00:00"}
        st["shared_report"] = {"language": "darija", "dossier_number": "DOS-TEST"}
        html = c.get("/app").data.decode()
        assert "قاعة الانتظار" in html  # carte salle d'attente + position #n/total
    finally:
        st["waiting"] = None
        st["shared_report"] = None
        if backup is None:
            st.pop("reminders", None)
        else:
            st["reminders"] = backup
        saha_web._persist_stores()


def test_doctor_message_and_patient_reply_flow():
    st = _st()
    backup = st.get("messages")
    try:
        st["messages"] = []
        st["shared_report"] = {"language": "darija", "dossier_number": "DOS-TEST"}
        cd = _login_doctor()
        # message type (canned)
        assert cd.post("/doctor/patient/amine/message", data={"canned": "0"}).status_code in (302, 303)
        assert st["messages"][-1]["from"] == "doctor"
        assert "Kifech daz nhar" in st["messages"][-1]["text"]
        # le patient voit le message et repond
        c = _login_amine()
        html = c.get("/app/messages").data.decode()
        assert "Kifech daz nhar" in html
        assert c.post("/app/messages", data={"text": "guet, mazal swia3"}).status_code in (302, 303)
        assert st["messages"][-1]["from"] == "patient"
        # la reponse remonte dans la fiche docteur
        html = cd.get("/doctor/patient/amine").data.decode()
        assert "guet, mazal swia3" in html
    finally:
        st["shared_report"] = None
        if backup is None:
            st.pop("messages", None)
        else:
            st["messages"] = backup
        saha_web._persist_stores()


def test_doctor_reminder_requires_patient_consent():
    st = _st()
    backup = st.get("reminders")
    try:
        st["reminders"] = []
        cd = _login_doctor()
        # sans la case d'accord : rien n'est ajoute
        cd.post("/doctor/patient/amine/reminder", data={"label": "dwa", "when": "soir"})
        assert st["reminders"] == []
        # avec l'accord : le rappel arrive cote patient
        cd.post("/doctor/patient/amine/reminder",
                data={"label": "dwa n-nom", "when": "22:00", "consent": "yes"})
        assert st["reminders"] == [{"label": "dwa n-nom", "when": "22:00", "done": False}]
    finally:
        if backup is None:
            st.pop("reminders", None)
        else:
            st["reminders"] = backup
        saha_web._persist_stores()


def test_capsules_structures_and_secretary_form_visible():
    c = _login_amine()
    html = c.get("/app/capsules").data.decode()
    assert "الاكتئاب" in html  # capsule depression en darija
    html = c.get("/app/structures").data.decode()
    assert "Cheikh Khalifa" in html and "درهم" in html  # Casablanca + cout en dirhams
    cd = _login_doctor()
    assert "secretary" in cd.get("/doctor").data.decode()  # formulaire de creation


def test_build_resume_and_absence_days():
    p = {"checkins": [{"mood": 1, "sleep": 1, "anxiety": 4, "date": "2099-01-01"},
                      {"mood": 2, "sleep": 1, "anxiety": 4, "date": "2099-01-02"},
                      {"mood": 5, "sleep": 3, "anxiety": 2, "date": "2099-01-03"},
                      {"mood": 5, "sleep": 3, "anxiety": 2, "date": "2099-01-04"}]}
    lines = saha_web.build_resume(p)
    assert any("humeur" in l for l in lines) and len(lines) <= 3
    p2 = {"checkins": []}
    assert saha_web.build_resume(p2) == ["pas encore de check-ins suffisants pour le resume"]
    # alerte d'abandon : 9 jours sans contact -> >= 5
    assert saha_web.absence_days({"id": "n-importe", "waiting_since_days": 9}) == 9
    assert saha_web.absence_days({"id": "n-importe", "waiting_since_days": 2}) is None


def test_secretary_role_rdv_only():
    from app.runtime_store import save_persisted
    sec_user = "sec_test_v11"
    had = saha_web.SECRETARIES.get(sec_user)
    try:
        cd = _login_doctor()
        assert cd.post("/doctor/secretary", data={
            "username": sec_user, "password": "secret123",
            "full_name": "Nadia Testovitch"}).status_code in (302, 303)
        assert sec_user in saha_web.SECRETARIES
        assert saha_web.SECRETARIES[sec_user]["doctor_id"] == saha_web.USERS_DOCTORS["dr.amrani"]["id"]
        # connexion secretaire -> dashboard RDV
        cs = saha_web.app.test_client()
        assert cs.post("/login", data={"username": sec_user, "password": "secret123",
                                       "role": "secretary"}).status_code in (302, 303)
        html = cs.get("/secretary").data.decode()
        assert "Salma Kabbaj" in html  # RDV du medecin
        assert "Rouges" not in html and "PHQ" not in html  # JAMAIS de donnees medicales
        # la secretaire ne peut PAS acceder au dashboard medecin (403 -> redirect login)
        r = cs.get("/doctor")
        assert r.status_code in (302, 303, 403) and r.headers.get("Location", "").endswith("/login")
        r = cs.get("/doctor/patient/P-101")
        assert r.status_code in (302, 303, 403)
        # la secretaire place un RDV
        assert cs.post("/secretary/schedule", data={
            "pid": "P-101", "when": "2025-06-30 14:00"}).status_code in (302, 303)
        demo = next(x for x in saha_web.DEMO_PATIENTS if x["id"] == "P-101")
        assert demo["appointment"]["suggested"] == "2025-06-30 14:00"
    finally:
        if had is None:
            saha_web.SECRETARIES.pop(sec_user, None)
        else:
            saha_web.SECRETARIES[sec_user] = had
        saha_web._persist_stores()


def test_report_survit_apres_restart_session_moteur():
    """Regression : apres redemarrage (engine_sid perdu), /app/report doit
    reconstruire le rapport depuis l'etat persiste SANS crash 500."""
    st = _st()
    backup = {k: st.get(k) for k in ("last_triage", "engine_sid", "shared_report", "consent", "waiting")}
    try:
        st["engine_sid"] = None  # comme apres un restart du serveur
        st["last_triage"] = {
            "language": "darija",
            "detected_symptoms": [{"id": "cchat", "label_fr": "Insomnie",
                                   "label_ar": "الأرق", "expression": "ma kanrqdch"}],
            "mental_flags": [{"id": "mh_depression", "label_fr": "Depression",
                              "label_ar": "الاكتئاب", "dsm_code": "F32"}],
            "urgency": "RED", "summary": "ma kanrqdch kl lila",
            "duration": {"value": 1, "unit": "mois"},
            "advice": ["hygiene de sommeil"],
            "recommended_specialties": ["psychiatre"],
        }
        c = _login_amine()
        r = c.get("/app/report")
        assert r.status_code == 200, "pas de crash 500 apres restart"
        html = r.data.decode()
        assert "Insomnie" in html and "الأرق" in html
        assert "Amine" in html
        # le rapport reste partageable : consentement -> envoye au medecin
        st["shared_report"] = None
        r = c.post("/app/report", data={"consent": "yes", "doctor_id": "DR-DEMO-001"})
        html = r.data.decode()
        assert r.status_code == 200
        assert ("Rapport partag" in html) or ("بموافق" in html)  # confirmation fr ou darija
        assert st["shared_report"]["urgency"] == "RED"
    finally:
        for k, v in backup.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        saha_web._persist_stores()


# ==================== V12 : docteur + famille ====================

def test_journal_acces_audit():
    """Journal d'acces : chaque contact depose une trace visible au medecin."""
    st = _st()
    backup = {k: st.get(k) for k in ("shared_report", "access_log")}
    try:
        st["shared_report"] = {"language": "darija", "dossier_number": "DOS-TEST"}
        cd = _login_doctor()
        cd.get("/doctor/patient/amine")  # ouverture de la fiche
        html = cd.get("/doctor/patient/amine").data.decode()
        assert ("Journal d'acc" in html) or ("سجل الدخول" in html)
        assert "Consultation du dossier patient" in html
        assert "Dr Dr." not in html
    finally:
        for k, v in backup.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        saha_web._persist_stores()


def test_orientation_vers_confrere_flot_complet():
    """Orientation : le cas arrive dans la liste du confrere + patient informe."""
    from uuid import uuid4
    target_user = "dr.ref" + uuid4().hex[:5]
    st = _st()
    backup = {k: st.get(k) for k in ("shared_report", "referral", "messages")}
    had_target = saha_web.USERS_DOCTORS.get(target_user)
    try:
        target_id = "DR-" + uuid4().hex[:6].upper()
        saha_web.USERS_DOCTORS[target_user] = {
            "id": target_id, "username": target_user,
            "password_hash": saha_web.hash_pw("test1234"),
            "full_name": "Dr. Farida Bruno", "specialty": "psychologue", "city": "Rabat",
        }
        saha_web.ENGINE.agent.doctors.upsert_registered([saha_web.USERS_DOCTORS[target_user]])
        st["shared_report"] = {"language": "darija", "dossier_number": "DOS-TEST"}
        cd = _login_doctor()
        # sans accord : rien ne bouge
        cd.post("/doctor/patient/amine/refer", data={"doctor_id": target_id, "reason": "suivi psy"})
        assert st.get("referral") is None
        # avec l'accord du patient : orientation enregistree
        cd.post("/doctor/patient/amine/refer",
                data={"doctor_id": target_id, "reason": "suivi psychologue indique", "consent": "yes"})
        assert st["referral"]["doctor_id"] == target_id
        # le patient recoit un message clair, sans jargon
        msgs = st.get("messages", [])
        assert any("Recommandation" in m["text"] and target_id not in m["text"] for m in msgs)
        # le confrere voit le patient dans SA liste
        cd2 = saha_web.app.test_client()
        cd2.post("/login", data={"username": target_user, "password": "test1234", "role": "doctor"})
        html2 = cd2.get("/doctor").data.decode()
        assert "Amine Berrada" in html2
    finally:
        for k, v in backup.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        if had_target is None:
            saha_web.USERS_DOCTORS.pop(target_user, None)
        else:
            saha_web.USERS_DOCTORS[target_user] = had_target
        saha_web.ENGINE.agent.doctors.upsert_registered(list(saha_web.USERS_DOCTORS.values()))
        saha_web._persist_stores()


def test_collab_medecin_psychologue():
    """Collaboration : le dossier partage arrive chez le 2eme professionnel."""
    from uuid import uuid4
    target_user = "dr.collab" + uuid4().hex[:5]
    st = _st()
    backup = {k: st.get(k) for k in ("shared_report", "collab")}
    had_target = saha_web.USERS_DOCTORS.get(target_user)
    try:
        target_id = "DR-" + uuid4().hex[:6].upper()
        saha_web.USERS_DOCTORS[target_user] = {
            "id": target_id, "username": target_user,
            "password_hash": saha_web.hash_pw("test1234"),
            "full_name": "Dr. Hicham Diallo", "specialty": "psychiatre", "city": "Fes",
        }
        st["shared_report"] = {"language": "darija", "dossier_number": "DOS-TEST"}
        cd = _login_doctor()
        cd.post("/doctor/patient/amine/collab",
                data={"doctor_id": target_id, "consent": "yes"})
        assert any(c["doctor_id"] == target_id for c in st.get("collab", []))
        # pas de doublon si on repete
        cd.post("/doctor/patient/amine/collab", data={"doctor_id": target_id, "consent": "yes"})
        assert len([c for c in st["collab"] if c["doctor_id"] == target_id]) == 1
        cd2 = saha_web.app.test_client()
        cd2.post("/login", data={"username": target_user, "password": "test1234", "role": "doctor"})
        html2 = cd2.get("/doctor").data.decode()
        assert "Amine Berrada" in html2
    finally:
        for k, v in backup.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        if had_target is None:
            saha_web.USERS_DOCTORS.pop(target_user, None)
        else:
            saha_web.USERS_DOCTORS[target_user] = had_target
        saha_web.ENGINE.agent.doctors.upsert_registered(list(saha_web.USERS_DOCTORS.values()))
        saha_web._persist_stores()


def test_compte_rendu_seance():
    """Le medecin dict sa note post-consultation : enregistree et relue."""
    st = _st()
    backup = {k: st.get(k) for k in ("shared_report", "consult_notes", "access_log")}
    try:
        st["shared_report"] = {"language": "darija", "dossier_number": "DOS-TEST"}
        cd = _login_doctor()
        assert cd.post("/doctor/patient/amine/consult-note",
                       data={"text": "Seance calme, plan de securite revise"}).status_code in (302, 303)
        assert st["consult_notes"][-1]["text"] == "Seance calme, plan de securite revise"
        html = cd.get("/doctor/patient/amine").data.decode()
        assert "Seance calme, plan de securite revise" in html
        # trace dans le journal d'acces
        assert any("Compte rendu ajoute" in a["what"] for a in st.get("access_log", []))
    finally:
        for k, v in backup.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        saha_web._persist_stores()


def test_mode_famille_et_lien_accueil():
    st = _st()
    backup = st.get("family")
    try:
        st["family"] = []
        c = _login_amine()
        # le lien existe sur la page d'accueil
        assert "/app/family" in c.get("/app").data.decode()
        # ajout (max 4)
        for i in range(5):
            assert c.post("/app/family", data={"action": "add", "name": "f" + str(i),
                                               "phone": "06"}).status_code in (302, 303)
        assert len(st["family"]) == 4, "maximum 4 proches"
        html = c.get("/app/family").data.decode()
        assert "f0" in html
        # suppression
        c.post("/app/family", data={"action": "del", "i": "0"})
        assert [f["name"] for f in st["family"]] == ["f1", "f2", "f3"]
        # un anonyme n'a pas acces
        c2 = saha_web.app.test_client()
        assert c2.get("/app/family").status_code in (302, 303, 403)
    finally:
        if backup is None:
            st.pop("family", None)
        else:
            st["family"] = backup
        saha_web._persist_stores()


def test_chat_marche_avec_ancien_etat_sans_cles_nouvelles():
    """Regression : un patient dont l'etat persiste date d'avant un champ
    (ex: 'evidence') ne doit pas faire planter le chat (KeyError 500)."""
    st = _st()
    backup = dict(st)
    try:
        # etat cloture : un vieux dictionnaire sans 'evidence' ni 'scales_history'
        saha_web.STATE["amine"] = {"engine_sid": None, "mode": "text",
                                   "last_triage": None, "shared_report": None}
        c = saha_web.app.test_client()
        c.post("/login", data={"username": "amine", "password": "demo1234", "role": "patient"})
        r = c.post("/api/chat", data='{"text": "je suis triste, ma kan3ssch"}',
                   content_type="application/json")
        assert r.status_code == 200, r.get_data(as_text=True)[:200]
        out = r.get_json()
        assert out.get("reply")
        assert saha_web.STATE["amine"].get("evidence")
    finally:
        saha_web.STATE["amine"] = backup
        saha_web._persist_stores()
