"""SAHABOT Clinical — application web demo (hackathon sante + IA, Maroc).

Roles :
- PATIENT : 100% gratuit — pre-triage conversationnel (3 modes), check-in quotidien,
  annuaire, numeros d'urgence, rapport a valider avant envoi, suppression de donnees.
- MEDECIN/CABINET : abonnement (essai 14j puis 250 MAD/mois, simule) — patients tries
  par urgence, rapports, humeur, notes, suivi a distance, RDV, stats.

Le moteur IA vit dans ai_engine.py (il-meme construit sur app/ — 40 tests pytest).
SAHABOT ne fournit PAS de diagnostic medical. En cas d'urgence : 141 (SAMU Maroc).
"""
from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path

from flask import (Flask, abort, jsonify, redirect, render_template,
                   request, session, url_for)

from ai_engine import get_engine
from app.knowledge.scales import compute_scales
from app.reports.generator import build_report
from app.runtime_store import load_persisted, save_persisted

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "clinical_data.json").read_text(encoding="utf-8"))

app = Flask(__name__)
app.secret_key = "sahabot-hackathon-demo-key"

ENGINE = get_engine()

# ---------------------- stores (memoire, demo) ----------------------
USERS_PATIENTS = {u["username"]: dict(u) for u in DATA["users"]["patients"]}
USERS_DOCTORS = {u["username"]: dict(u) for u in DATA["users"]["doctors"]}
DEMO_PATIENTS = [dict(p) for p in DATA["demo_patients"]]

# etat web par patient : session moteur, check-ins, consentement, partage
STATE: dict[str, dict] = {}

# ---------------------- persistance (survit au restart) ----------------------

def _restore_stores():
    """Au demarrage : remettre les patients/etats sauvegardes dans data/runtime_state.json."""
    store = load_persisted()
    for username, user in (store.get("patients") or {}).items():
        USERS_PATIENTS[username] = dict(user)
    for username, user in (store.get("doctors") or {}).items():
        USERS_DOCTORS[username] = dict(user)
    for uid, st in (store.get("states") or {}).items():
        st = dict(st)
        # les sessions du moteur vivent seulement en RAM : on repart d'une
        # session neuve, mais rapports/consentement/check-ins/notes/alertes
        # sont conserves
        st["engine_sid"] = None
        STATE[uid] = st
    for pid, overrides in (store.get("demo_patients") or {}).items():
        target = next((x for x in DEMO_PATIENTS if x["id"] == pid), None)
        if target is not None:
            target.update(overrides)


def _persist_stores():
    """Apres chaque modification : ecrire l'etat complet sur disque."""
    try:
        save_persisted({
            "patients": USERS_PATIENTS,
            "doctors": USERS_DOCTORS,
            "states": STATE,
            "demo_patients": {
                p["id"]: {k: p[k] for k in ("notes", "alerts", "appointment") if k in p}
                for p in DEMO_PATIENTS
            },
        })
    except (OSError, TypeError):
        pass  # la demo continue meme si le disque est en lecture seule


def _sync_registered_doctors():
    """Medecins reels (comptes inscrits) -> annuaire visible par les patients."""
    try:
        ENGINE.agent.doctors.upsert_registered(list(USERS_DOCTORS.values()))
    except Exception:
        pass  # la demo continue meme si l'annuaire ne se synchronise pas


_restore_stores()
_sync_registered_doctors()

LANG_ORDER = ["fr", "darija", "ar"]
RTL_LANGS = {"darija", "ar"}


def ui_lang() -> str:
    return session.get("ui_lang", "darija")


def t(fr: str, darija: str, ar: str) -> str:
    return {"fr": fr, "darija": darija, "ar": ar}[ui_lang()]


app.jinja_env.globals.update(
    L=ui_lang, T=t, RTL=None, clinical=DATA, lang_order=LANG_ORDER,
)


@app.context_processor
def inject_ui():
    lang = ui_lang()
    # centre d'alertes (cloche) pour le medecin connecte
    bell = []
    if session.get("role") == "doctor" and session.get("uid"):
        try:
            bell = [(pid, name, txt, urgency_badge(txt))
                    for pid, name, txt in doctor_alerts(current_user()["id"])]
        except Exception:
            bell = []
    return {
        "L": lang,
        "is_rtl": lang in RTL_LANGS,
        "T": lambda fr, darija, ar: {"fr": fr, "darija": darija, "ar": ar}[lang],
        "clinical": DATA,
        "user": current_user(),
        "bot_name": "Saha",
        "ENGINE": ENGINE,
        "bell_alerts": bell,
    }


@app.template_filter("md_mini")
def md_mini(text: str) -> str:
    """Mini-rendu markdown (titres + listes) pour le rapport cote docteur."""
    import html as _html
    out = []
    for line in (text or "").splitlines():
        line = line.rstrip()
        esc = _html.escape(line)
        if not esc:
            continue
        if line.startswith("## "):
            out.append(f"<b>{esc[3:]}</b>")
        elif line.startswith("# "):
            out.append(f"<b class='md-h1'>{esc[2:]}</b>")
        elif line.startswith("- "):
            out.append(f"&nbsp;&nbsp;• {esc[2:]}")
        else:
            out.append(esc)
    return "<br>".join(out)


def current_user():
    uid = session.get("uid")
    role = session.get("role")
    if not uid:
        return None
    if role == "patient":
        return USERS_PATIENTS.get(uid)
    if role == "doctor":
        return USERS_DOCTORS.get(uid)
    return None


def hash_pw(pw: str) -> str:
    return hashlib.sha256(("sahabot-demo-salt::" + pw).encode("utf-8")).hexdigest()


def patient_state(uid: str) -> dict:
    if uid not in STATE:
        STATE[uid] = {
            "engine_sid": None,
            "mode": "text",
            "checkins": [],
            "consent": None,          # {"doctor_id":..., "given": True, "at": ...}
            "shared_report": None,    # dernier rapport partage
            "last_triage": None,
            "evidence": [],           # [{text, terms}] : paroles -> termes cliniques
            "scales": None,           # PHQ-9 / GAD-7 estimes depuis la conversation
            "scales_history": [],     # [{date, phq9, gad7}] pour l'evolution
        }
    return STATE[uid]


def doctor_patients(doctor_id: str) -> list[dict]:
    """Patients lies au medecin : demo + comptes reellement partages."""
    linked = [p for p in DEMO_PATIENTS if p.get("linked_doctor") == doctor_id]
    for st_uid, st in STATE.items():
        user = USERS_PATIENTS.get(st_uid)
        if not user or user.get("linked_doctor") != doctor_id:
            continue
        if not st.get("shared_report"):
            continue
        triage = st.get("last_triage") or {}
        report = st["shared_report"]
        linked.append({
            "id": st_uid,
            "full_name": user["full_name"],
            "city": user.get("city"),
            "age": user.get("age"),
            "sex": user.get("sex"),
            "language": report.get("language", "darija"),
            "dossier_number": report.get("dossier_number", user.get("dossier_number", "")),
            "urgency": triage.get("urgency", "GREEN"),
            "detected_symptoms": [d.get("label_fr") for d in triage.get("detected_symptoms", [])]
                                 + [m.get("label_fr") for m in triage.get("mental_flags", [])],
            "mental_flags": [m.get("label_fr") for m in triage.get("mental_flags", [])],
            "report": report,
            "mood_history": [c["mood"] for c in st.get("checkins", [])][-7:] or None,
            "anxiety_history": [c["anxiety"] for c in st.get("checkins", [])][-7:] or None,
            "checkins": st.get("checkins", [])[-7:],
            "notes": st.setdefault("notes", []),
            "alerts": st.setdefault("alerts", []),
            "consent_given": True,
            "waiting_since_days": 0,
            "appointment": {"status": "new_shared", "suggested": report.get("destination", "")},
            "report_markdown": report.get("markdown", ""),
            "anamnese": report.get("anamnese"),
            "duration_txt": report.get("duration", ""),
            "evidence": report.get("evidence", []),
            "scales": report.get("scales"),
            "scales_history": report.get("scales_history", []),
        })
    order = {"RED": 0, "NEW_ORANGE": 1, "ORANGE": 1, "GREEN": 2}
    return sorted(linked, key=lambda p: order.get(p.get("urgency", "GREEN"), 1))


def push_alert(doctor_id: str, patient_name: str, text: str):
    for p in DEMO_PATIENTS:
        if p["full_name"] == patient_name and doctor_id == p.get("linked_doctor"):
            p.setdefault("alerts", []).insert(0, text)
            return
    # patients reels : alerts stockees dans leur etat runtime
    for st_uid, st in STATE.items():
        user = USERS_PATIENTS.get(st_uid)
        if user and user.get("full_name") == patient_name and user.get("linked_doctor") == doctor_id:
            st.setdefault("alerts", []).insert(0, text)
            return


def build_brief(p: dict) -> dict:
    """Brief AVANT consultation (lisable en 30 secondes) + traducteur + echelles."""
    is_real = p["id"] in STATE and STATE[p["id"]].get("shared_report")
    evidence = (p.get("evidence") or []) if is_real else \
               ([{"text": (p.get("report_summary") or ""),
                  "langs": list(p.get("mental_flags") or []),
                  "terms": _demo_terms(p)}] if p.get("report_summary") or p.get("mental_flags") else [])
    duration = p.get("duration_txt") or ("" if is_real else "")
    crisis = (p.get("urgency") == "RED")
    demo_dur = None
    if not is_real:
        blob = ((p.get("report_summary") or "") + " " + " ".join(e.get("text", "") for e in evidence)).lower()
        demo_dur = {"value": 4, "unit": "semaines"} if any(m in blob for m in ("semain", "mois", "شهر", "سيمان")) else None
    scales = p.get("scales") or compute_scales(evidence, p.get("duration") and None or demo_dur, crisis)
    questions = p.get("doctor_questions") or ""
    if isinstance(questions, str):
        questions = [q for q in questions.split("|") if q.strip()][:5]
    return {
        "urgency": p.get("urgency", "GREEN"),
        "anamnese": p.get("anamnese") or p.get("report_summary") or "",
        "duration": duration or "",
        "destination": (p.get("appointment", {}) or {}).get("suggested", "") or p.get("destination", ""),
        "questions": questions[:5],
        "evidence": evidence,
        "scales": scales,
    }


def _demo_terms(p: dict) -> list[str]:
    """Ids cliniques approximatifs pour les patients demo (depuis leurs libelles)."""
    blob = ((p.get("report_summary") or "") + " "
            + " ".join(p.get("detected_symptoms") or []) + " "
            + " ".join(p.get("mental_flags") or [])).lower()
    terms = []
    for key, term in (("suicid", "mh_depression"), ("crise", "mh_depression"),
                      ("depress", "mh_depression"), ("anxi", "mh_anxiety"),
                      ("angoiss", "mh_anxiety"), ("paniq", "mh_panic"),
                      ("insomn", "mh_insomnie"), ("sommeil", "mh_insomnie"),
                      ("phobi", "mh_phobie_sociale"), ("toc", "mh_toc"),
                      ("traumat", "mh_ptsd"), ("fatig", "fatigue"),
                      ("appetit", "appetite_loss")):
        if key in blob and term not in terms:
            terms.append(term)
    return terms


def urgency_badge(text: str) -> str:
    """Couleur d'alerte : ROUGE si drapeau rouge, ORANGE si rapport, sinon GRIS."""
    low = (text or "").lower()
    if "rouge" in low or "crise" in low or "urgence imm" in low:
        return "RED"
    if "rapport" in low:
        return "ORANGE"
    return "GREY"


def doctor_alerts(doctor_id: str) -> list[tuple[str, str, str]]:
    """Centre d'alertes : (patient_id, nom, texte) — plus recente d'abord."""
    out = []
    for p in doctor_patients(doctor_id):
        for a in p.get("alerts") or []:
            out.append((p["id"], p["full_name"], a))
    return list(reversed(out[-24:]))


@app.route("/doctor/agenda")
def doctor_agenda():
    """Agenda intelligent : RDV tries par urgence, creneaux prioritaires
    a proposer, liberations de creneaux pour les patients stables."""
    require_doctor()
    patients = doctor_patients(current_user()["id"])
    slots = ["Demain 09h00", "Demain 10h30", "Demain 14h00", "Demain 16h30",
             "Apres-demain 09h00", "Apres-demain 11h00"]
    planned, todo, stable = [], [], []
    for p in patients:
        appt = p.get("appointment") or {}
        if appt.get("status") == "planned":
            planned.append(p)
        elif p.get("urgency") == "GREEN" and not (p.get("alerts") or []):
            stable.append(p)
        else:
            todo.append((p, slots[len(planned) + len(todo) % len(slots)]))
    return render_template("agenda.html", planned=planned, todo=todo, stable=stable)


@app.route("/doctor/schedule-first", methods=["POST"])
def doctor_schedule_first():
    """Un clic : accepter un creneau prioritaire propose par l'agenda."""
    require_doctor()
    pid = request.form.get("pid")
    when = request.form.get("when")
    target = next((x for x in DEMO_PATIENTS if x["id"] == pid), None)
    if target is None and pid in STATE:
        STATE[pid]["appointment"] = {"status": "planned", "suggested": when}
    elif target is not None:
        target["appointment"] = {"status": "planned", "suggested": when}
    if target is not None or pid in STATE:
        _persist_stores()
    return redirect(url_for("doctor_agenda"))


# ---------------------- pages publiques ----------------------
@app.route("/")
def index():
    if current_user():
        role = session["role"]
        return redirect(url_for("doctor_dash" if role == "doctor" else "patient_home"))
    return render_template("index.html")


@app.route("/lang/<code>")
def set_lang(code: str):
    if code in LANG_ORDER:
        session["ui_lang"] = code
    return redirect(request.referrer or url_for("index"))


@app.route("/pricing")
def pricing():
    return render_template("pricing.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/emergencies")
def emergencies():
    nums = DATA["emergency_numbers"]
    return render_template("emergencies.html", nums=nums)


# ---------------------- auth ----------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        role = request.form.get("role") or "patient"
        store = USERS_PATIENTS if role == "patient" else USERS_DOCTORS
        user = store.get(username)
        if user and user["password_hash"] == hash_pw(password):
            session["uid"], session["role"] = username, role
            return redirect(url_for("doctor_dash" if role == "doctor" else "patient_home"))
        error = "Identifiants invalides / données incorrectes"
    return render_template("login.html", error=error)


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    role = request.values.get("role", "patient")  # ?role=doctor -> inscription medecin
    if role not in ("patient", "doctor"):
        role = "patient"
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        taken = username in (USERS_PATIENTS if role == "patient" else USERS_DOCTORS)
        if not username or taken:
            error = "Nom d'utilisateur invalide ou deja pris"
        elif len(request.form.get("password") or "") < 6:
            error = "Mot de passe : 6 caracteres minimum"
        elif role == "doctor" and not (request.form.get("specialty") or "").strip():
            error = "Specialite obligatoire pour un medecin"
        if role == "patient":
            USERS_PATIENTS[username] = {
                "id": f"P-{uuid.uuid4().hex[:8].upper()}",
                "username": username,
                "password_hash": hash_pw(request.form["password"]),
                "full_name": request.form.get("full_name") or username,
                "city": request.form.get("city") or "",
                "age": request.form.get("age") or "",
                "sex": request.form.get("sex") or "F",
                "language": request.form.get("language") or "darija",
                "dossier_number": f"DOS-{uuid.uuid4().hex[:8].upper()}",
                "linked_doctor": "DR-DEMO-001",
            }
            _persist_stores()
            session["uid"], session["role"] = username, "patient"
            return redirect(url_for("patient_home"))
        # inscription medecin : essai gratuit 14 jours, dashboard complet
        USERS_DOCTORS[username] = {
            "id": f"DR-{uuid.uuid4().hex[:8].upper()}",
            "username": username,
            "password_hash": hash_pw(request.form["password"]),
            "full_name": request.form.get("full_name") or username,
            "specialty": (request.form.get("specialty") or "generaliste").strip(),
            "city": request.form.get("city") or "Casablanca",
            "subscription": {"status": "trial", "days_left": 14},
        }
        _persist_stores()
        _sync_registered_doctors()  # desormais trouvable dans l'annuaire des patients
        session["uid"], session["role"] = username, "doctor"
        return redirect(url_for("doctor_dash"))
    cities = ["Casablanca", "Rabat", "Marrakech", "Fes", "Agadir", "Tanger", "Oujda", "Meknes"]
    specialties = ["generaliste", "psychiatre", "psychologue"]
    return render_template("register.html", error=error, cities=cities,
                           specialties=specialties, role=role)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------------- patient ----------------------
def require_patient():
    if session.get("role") != "patient":
        abort(403)


@app.route("/app")
def patient_home():
    require_patient()
    return render_template("welcome.html")


@app.route("/app/chat")
def patient_chat():
    require_patient()
    mode = request.args.get("mode", "text")
    if mode not in ("text", "audio_messages", "call"):
        mode = "text"
    user = current_user()
    st = patient_state(session["uid"])
    st["mode"] = mode
    if not st.get("engine_sid"):
        started = ENGINE.start_session(user, mode=mode, lang=user.get("language"))
        st["engine_sid"] = started["session_id"]
        greet = ENGINE.agent.get(started["session_id"])
        first = None
    else:
        first = None
    return render_template("chat.html", mode=mode)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    require_patient()
    payload = request.get_json(force=True, silent=True) or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "empty"}), 400
    st = patient_state(session["uid"])
    if not st.get("engine_sid"):
        started = ENGINE.start_session(current_user(), mode=st.get("mode", "text"))
        st["engine_sid"] = started["session_id"]
    out = ENGINE.analyze(text, st["engine_sid"], mode=st.get("mode", "text"))
    # on garde toujours le dernier etat de triage (meme intermediaire)
    st["last_triage"] = out
    # EVIDENCE : paroles du patient -> termes cliniques (traducteur + echelles)
    terms = [d["id"] for d in out.get("detected_symptoms", [])] + \
            [m["id"] for m in out.get("mental_flags", [])]
    if text or terms:
        st["evidence"] = (st["evidence"] + [{
            "text": text,
            "terms": terms,
            "langs": [d["label_fr"] + "/" + d["label_ar"]
                      for d in out.get("detected_symptoms", [])
                      if d.get("expression")]
                   + [m["label_fr"] for m in out.get("mental_flags", [])],
        }])[-30:]
    st["scales"] = compute_scales(st["evidence"], out.get("duration"),
                                  out.get("crisis"))
    hist = st.setdefault("scales_history", [])
    import datetime as _dt
    today = _dt.datetime.now(_dt.timezone.utc).date().isoformat()
    entry = {"date": today, "phq9": st["scales"]["phq9"]["total"],
             "gad7": st["scales"]["gad7"]["total"]}
    if not hist or hist[-1]["date"] != today:
        hist.append(entry)
    else:
        hist[-1] = entry
    if out["urgency"] == "RED" and out["phase"] in ("briefed", "emergency", "mh_crisis"):
        push_alert(current_user().get("linked_doctor"), current_user()["full_name"],
                   "Drapeau ROUGE : idees de crise / urgence détectées — rapport a examiner immediatement")
    _persist_stores()
    return jsonify(out)


@app.route("/app/api/ask_mode", methods=["POST"])
def api_ask_mode():
    """Apres un message tape : 'Reponse par texte ou audio ?'"""
    require_patient()
    return jsonify({"question": T("Reponse par texte ou audio ?",
                                  "نلجاوبك بالكتابة ولا بالصوت؟", "أجيب بنص أم بالصوت؟"),
                    "options": ["text", "audio"]})


@app.route("/app/checkin", methods=["GET", "POST"])
def checkin():
    require_patient()
    st = patient_state(session["uid"])
    if request.method == "POST":
        st["checkins"].append({
            "day": len(st["checkins"]) + 1,
            "mood": int(request.form.get("mood", 3)),
            "sleep": int(request.form.get("sleep", 3)),
            "anxiety": int(request.form.get("anxiety", 2)),
            "note": (request.form.get("note") or "").strip()[:300],
        })
        checkins = st["checkins"][-7:]
        if len(checkins) >= 4 and sum(c["mood"] for c in checkins[-4:]) <= 6:
            push_alert(current_user().get("linked_doctor"), current_user()["full_name"],
                       "Alerte suivi : humeur basse plusieurs jours consecutifs (check-ins)")
        _persist_stores()
        return redirect(url_for("checkin"))
    return render_template("checkin.html", checkins=st["checkins"][-7:], total=len(st["checkins"]))


@app.route("/app/doctors")
def patient_doctors():
    require_patient()
    city = request.args.get("city") or (current_user().get("city") or "")
    specialty = request.args.get("specialty") or None
    items = ENGINE.doctors(city=city or None, specialties=[specialty] if specialty else None)
    return render_template("doctors.html", doctors=items, city=city, specialty=specialty)


@app.route("/app/report", methods=["GET", "POST"])
def patient_report():
    require_patient()
    st = patient_state(session["uid"])
    user = current_user()
    triage = st.get("last_triage")
    if triage is None:
        return render_template("report.html", no_data=True)
    engine_session = ENGINE.get(st["engine_sid"])
    report = build_report(engine_session, ENGINE.agent.kb, ENGINE.agent.mh)
    report["ai_summary"] = ENGINE.summary_for_doctor(engine_session, language_of(report))
    report["pre_analysis_label"] = "Pré-analyse IA — PAS un diagnostic médical"
    if request.method == "POST":
        if request.form.get("consent") != "yes":
            return redirect(url_for("patient_report"))
        doctor_id = request.form.get("doctor_id") or user.get("linked_doctor")
        st["consent"] = {"doctor_id": doctor_id, "given": True}
        st["shared_report"] = {
            "dossier_number": report["dossier_number"],
            "language": report["interaction"]["language"],
            "urgency": triage.get("urgency", "GREEN"),
            "destination": report.get("destination"),
            "markdown": report["markdown"],
            "sent_at": report["generated_at"],
            # enrichissement dashboard : brief + traducteur + echelles
            "anamnese": triage.get("summary") or report.get("anamnese_patient"),
            "duration": report.get("duration", ""),
            "evidence": st.get("evidence", []),
            "scales": st.get("scales"),
            "scales_history": st.get("scales_history", []),
        }
        push_alert(doctor_id, user["full_name"],
                   "Rapport recu (avec le consentement du patient) — urgence " + triage.get("urgency", "GREEN"))
        if triage.get("urgency") == "RED":
            push_alert(doctor_id, user["full_name"],
                       "Drapeau ROUGE partage par le patient — consultation immediate conseillee")
        _persist_stores()
        return render_template("report.html", sent=True, report=report,
                               shared_doctor_id=doctor_id, triage=triage, consent_text=DATA["consent"])
    return render_template("report.html", report=report, triage=triage, consent_text=DATA["consent"])


def language_of(report: dict) -> str:
    return report.get("interaction", {}).get("language", "darija")


@app.route("/app/data/delete", methods=["GET", "POST"])
def delete_data():
    require_patient()
    if request.method == "POST":
        uid = session["uid"]
        STATE.pop(uid, None)
        u = USERS_PATIENTS.get(uid)
        if u:
            u.pop("shared_report", None)
        _persist_stores()
        session.clear()
        return redirect(url_for("index"))
    return render_template("delete.html")


# ---------------------- medecin ----------------------
def require_doctor():
    if session.get("role") != "doctor":
        abort(403)


@app.route("/doctor")
def doctor_dash():
    require_doctor()
    user = current_user()
    doctor_id = user["id"]
    urg = request.args.get("urgency") or ""
    patients = doctor_patients(doctor_id)
    if urg in ("RED", "ORANGE", "GREEN"):
        patients = [p for p in patients if p.get("urgency", "GREEN").endswith(urg) or p.get("urgency") == urg]
    counts = {"RED": 0, "ORANGE": 0, "GREEN": 0}
    allp = doctor_patients(doctor_id)
    for p in allp:
        u = p.get("urgency", "GREEN")
        key = "RED" if u == "RED" else ("GREEN" if u == "GREEN" else "ORANGE")
        counts[key] += 1
    alerts = [(p["id"], p["full_name"], a) for p in doctor_patients(doctor_id) for a in p.get("alerts", [])][-8:]
    stats = DATA["clinic_stats"]
    return render_template("doctor_dash.html", patients=patients, counts=counts, alerts=alerts,
                           stats=stats, filter=urg, total=len(allp))


@app.route("/doctor/patient/<pid>")
def doctor_patient(pid: str):
    require_doctor()
    allp = doctor_patients(current_user()["id"])
    p = next((x for x in allp if x["id"] == pid), None)
    if p is None:
        abort(404)
    brief = build_brief(p)
    return render_template("doctor_patient.html", p=p, brief=brief)


@app.route("/doctor/patient/<pid>/note", methods=["POST"])
def doctor_note(pid: str):
    require_doctor()
    allp = doctor_patients(current_user()["id"])
    p = next((x for x in allp if x["id"] == pid), None)
    if p is None:
        abort(404)
    note = (request.form.get("note") or "").strip()
    if note:
        # notes privees : stockees cote etat runtime ou patient demo
        target = next((x for x in DEMO_PATIENTS if x["id"] == pid), None)
        if target is not None:
            target.setdefault("notes", []).append(note)
        else:
            STATE[pid].setdefault("notes", []).append(note)
        _persist_stores()
    return redirect(url_for("doctor_patient", pid=pid))


@app.route("/doctor/patient/<pid>/appointment", methods=["POST"])
def doctor_appointment(pid: str):
    require_doctor()
    allp = doctor_patients(current_user()["id"])
    p = next((x for x in allp if x["id"] == pid), None)
    if p is None:
        abort(404)
    when = (request.form.get("when") or "").strip()
    target = next((x for x in DEMO_PATIENTS if x["id"] == pid), None)
    if target is not None:
        target["appointment"] = {"status": "planned", "suggested": when}
    else:
        STATE[pid]["appointment"] = {"status": "planned", "suggested": when}
    _persist_stores()
    return redirect(url_for("doctor_patient", pid=pid))


@app.route("/doctor/subscribe", methods=["GET", "POST"])
def doctor_subscribe():
    require_doctor()
    if request.method == "POST":
        USERS_DOCTORS[session["uid"]]["subscription"] = {"status": "active", "days_left": 30}
        _persist_stores()
        return redirect(url_for("doctor_dash"))
    return render_template("subscribe.html")


@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "not found"}), 404
    return render_template("error.html", code=404), 404


@app.errorhandler(403)
def forbidden(e):
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
