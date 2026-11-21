"""SAHABOT Clinical — tests d'acceptation (parcours jury complet).

Execution : python test.py   (exit 0 = tout passe)
Couvre : auth 2 roles, conversation darija avec triage, protocole de crise RED,
check-in, rapport + consentement + partage medecin, dashboard docteur (filtres,
alertes, stats), pricing/privacy/emergencies, suppression de donnees.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_ui():
    spec = importlib.util.spec_from_file_location("sahabot_ui", str(ROOT / "app.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sahabot_ui"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ui = load_ui()
    c = ui.app.test_client()
    fails = []

    def check(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    def post(sid, text):
        r = c.post("/api/chat", json={"text": text})
        return r.get_json()

    ui.STATE.clear()
    ui.DEMO_PATIENTS[:] = [dict(p) for p in ui.DATA["demo_patients"]]

    # 1. pages publiques
    for path in ["/", "/pricing", "/privacy", "/emergencies", "/login", "/register"]:
        check(f"public {path}", c.get(path).status_code == 200)

    # 2. auth croisee refusee : /doctor en patient
    check("login amine (patient)", c.post("/login", data={"username": "amine", "password": "demo1234", "role": "patient"}).status_code in (302, 303))
    check("/doctor refuse au patient", c.get("/doctor").status_code in (302, 303, 403))

    # 3. accueil patient + 3 modes
    check("/app (3 modes)", b'audio_messages' in c.get("/app").data and b"mode=call" in c.get("/app").data)
    check("chat page", c.get("/app/chat?mode=text").status_code == 200)

    # 4. conversation darija -> triage complet
    o1 = post("s", "راسي كيوجعني")
    check("persist question (darija)", o1.get("follow_up_question"))
    seq = ["من يومين", "لا", "كنحس شويه قلقان", "لا، خاصني نمشي"]
    last = None
    for t in seq:
        out = post("s", t)
        last = out
    check("phase briefed a la fin", last and last.get("phase") in ("briefed", "emergency", "mh_crisis"))
    check("resumee genere", last and (last.get("summary") or "").find("راسي") >= 0)
    check("urgency dans {GREEN,ORANGE}", last and last.get("urgency") in ("GREEN", "ORANGE"))

    # 5. protocole de crise : RED + numbers
    out_cr = post("s2", "راني في خطر كبير، بغيت نموت")
    check("crise detectee", out_cr and out_cr.get("crisis") is True)
    check("crise => RED", out_cr and out_cr.get("urgency") == "RED")
    ui.STATE.clear()

    # 6. check-in + alerte
    for pair in [(3, 3, 2), (2, 2, 4), (1, 2, 4), (1, 2, 5)]:
        c.post("/app/checkin", data={"mood": pair[0], "sleep": pair[1], "anxiety": pair[2], "note": ""})
    check("checkins enregistres", len(ui.STATE["amine"]["checkins"]) == 4)

    # 7. rapport + partage consentant
    post("s", "كنحس براسي خانق")
    r = c.get("/app/report")
    check("rapport page", r.status_code == 200 and b"SAHABOT" in r.data)
    ok = c.post("/app/report", data={"consent": "yes", "doctor_id": "DR-DEMO-001"})
    check("partage rapport", ok.status_code == 200)
    check("consent stocke", ui.STATE["amine"]["consent"] and ui.STATE["amine"]["consent"]["given"])
    check("alerte rapport recu au docteur", ui.STATE["amine"].get("alerts") and
          any("Rapport recu" in a for a in ui.STATE["amine"]["alerts"]))

    # 8bis. recherche d'aidants par ville (accents-insensible + jamais vide)
    from app.knowledge.doctors import DoctorDirectory
    dd = DoctorDirectory()
    check("annuaire oujda = 2 medecins", len(dd.find(city="Oujda")) == 2)
    check("annuaire oujda+generaliste = D201",
          [d["id"] for d in dd.find(city="Oujda", specialties=["generaliste"])] == ["D201"])
    check("annuaire oujda+psychiatre = D202",
          [d["id"] for d in dd.find(city="Oujda", specialties=["psychiatre"])] == ["D202"])
    check("annuaire accents (meknes = Meknes)", len(dd.find(city="meknes")) == 2)
    check("annuaire ville inconnue -> fallback non vide", len(dd.find(city="VilleInconnue123")) > 0)

    # 8. cote docteur
    check("logout", c.get("/logout").status_code in (302, 303))
    check("login docteur", c.post("/login", data={"username": "dr.amrani", "password": "demo1234", "role": "doctor"}).status_code in (302, 303))
    dash = c.get("/doctor")
    check("dashboard", dash.status_code == 200)
    dash_text = dash.get_data(as_text=True)
    check("dashboard stats", "Patients suivis" in dash_text or "مرضى" in dash_text)
    check("patient partage visible", "Amine Berrada" in dash_text)
    check("filtre RED", c.get("/doctor?urgency=RED").status_code == 200)
    ppage = c.get("/doctor/patient/P-101")
    ptxt = ppage.get_data(as_text=True)
    check("fiche patient demo (rouge)",
          ppage.status_code == 200
          and ("idees suicidaires" in ptxt or "Drapeau" in ptxt)
          and "u-red" in ptxt)
    check("ajout note", c.post("/doctor/patient/P-101/note", data={"note": "Test note privee"}).status_code in (302, 303))
    check("planifier RDV", c.post("/doctor/patient/P-101/appointment", data={"when": "Demain 10h"}).status_code in (302, 303))
    c.post("/doctor/subscribe")
    check("abonnement simule", ui.USERS_DOCTORS["dr.amrani"]["subscription"]["status"] == "active")

    # 9. persistance : les donnees survivent au RESTART
    #     on vide la memoire comme le ferait un redemarrage, puis on recharge
    #     depuis data/runtime_state.json
    from app.runtime_store import load_persisted
    store = load_persisted()
    check("persistance: rapport partage sauvegarde", bool(store.get("states", {}).get("amine", {}).get("shared_report")))
    check("persistance: check-ins sauvegardes", len(store.get("states", {}).get("amine", {}).get("checkins", [])) > 0)
    check("persistance: note docteur sauvegardee",
          bool((store.get("demo_patients", {}).get("P-101", {}).get("notes")) or
               (store.get("states", {}).get("amine", {}).get("notes"))))
    ui.STATE.clear()
    ui.USERS_PATIENTS.clear()
    ui.DEMO_PATIENTS.clear()
    ui.DEMO_PATIENTS.extend([dict(p) for p in ui.DATA["demo_patients"]])
    ui._restore_stores()
    check("restart: compte patient recharge", "amine" in ui.USERS_PATIENTS)
    check("restart: rapport toujours la", ui.STATE.get("amine", {}).get("shared_report", {}).get("markdown"))
    check("restart: consentement conserve", ui.STATE.get("amine", {}).get("consent", {}).get("given"))
    check("restart: abonnement docteur conserve", ui.USERS_DOCTORS["dr.amrani"]["subscription"]["status"] == "active")

    # 10. suppression de donnees patient
    check("logout", c.get("/logout").status_code in (302, 303))
    c.post("/login", data={"username": "amine", "password": "demo1234", "role": "patient"})
    check("suppression donnees", c.post("/app/data/delete").status_code in (302, 303))
    check("state vide apres suppression", "amine" not in ui.STATE)

    print()
    if fails:
        print(f"{len(fails)} echec(s) : {fails}")
        return 1
    print("SAHABOT — tous les tests d'acceptation passent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
