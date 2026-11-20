from datetime import datetime, timezone

URGENCY_FR = {
    "SELF_CARE": "Legere - conseils a domicile, surveillance",
    "CONSULT": "A examiner - consulter un medecin generaliste",
    "CONSULT_URGENT": "Urgence moderee - consultation sous 24h",
    "EMERGENCY": "Urgence vitale - soins immediats",
}

LANG_FR = {"darija": "Darija (arabe marocain)", "ar": "Arabe", "fr": "Francais"}


def _mental_section(session, mh) -> list[dict]:
    """Section sante mentale du rapport (selection DSM-5 ecranee)."""
    items = []
    for fid in session.mh_flags:
        if fid == "crisis":
            items.append({
                "id": "crisis",
                "dsm_code": None,
                "label_fr": "Crise psychique (risque suicidaire / auto-agressivite)",
                "label_ar": "أزمة نفسية (خطر الانتحار / إيذاء الذات)",
                "referral": "psychiatre",
                "urgency": "EMERGENCY",
            })
            continue
        dis = (mh.get(fid) if mh else None) or {}
        label = dis.get("label", {})
        items.append({
            "id": fid,
            "dsm_code": dis.get("dsm_code"),
            "label_fr": label.get("fr", fid),
            "label_ar": label.get("ar", fid),
            "referral": dis.get("referral"),
            "urgency": dis.get("base_urgency"),
        })
    return items


def build_report(session, kb, mh=None) -> dict:
    detected = []
    for sid in session.symptoms:
        sym = kb.get(sid)
        detected.append({
            "id": sid,
            "label_fr": sym.get("label", {}).get("fr", sid),
            "label_ar": sym.get("label", {}).get("ar", sid),
        })
    specialties = []
    for sid in session.symptoms:
        for s in kb.get(sid).get("specialties", []):
            if s not in specialties:
                specialties.append(s)
    destination = specialties[0] if specialties else "generaliste"
    mental = _mental_section(session, mh)
    if session.mh_flags:
        refs = {m.get("referral") for m in mental if m.get("referral")}
        if "psychiatre" in refs:
            destination = "psychiatre"
        elif "psychologue" in refs and not specialties:
            destination = "psychologue"
    patient_lines = [
        m["text"] for m in session.transcript if m["role"] == "user"
    ]
    agent_lines = [
        m["text"] for m in session.transcript if m["role"] == "agent"
    ]
    duration_txt = ""
    if session.duration:
        duration_txt = f"{session.duration['value']} {session.duration['unit']}"
    report = {
        "dossier_number": session.dossier_number,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "destination": destination,
        "patient": {
            "full_name": session.speaker.get("name"),
            "age": session.speaker.get("age"),
            "sex": session.speaker.get("sex"),
            "city": session.speaker.get("city"),
        },
        "interaction": {
            "mode": session.mode,
            "language": session.lang,
        },
        "anamnese_patient": " | ".join(patient_lines),
        "agent_questions": " | ".join(agent_lines),
        "symptoms_detected": detected,
        "mental_health": mental,
        "severity": session.severity,
        "duration": duration_txt,
        "urgency": session.urgency,
        "urgency_fr": URGENCY_FR.get(session.urgency, ""),
        "emergency": session.emergency,
        "advice_given": session.advice_given,
        "recommended_specialties": specialties or ["generaliste"],
    }
    report["markdown"] = render_markdown(report)
    return report


def render_markdown(report: dict) -> str:
    patient = report["patient"]
    lines = [
        "# RAPPORT MEDICAL PRELIMINAIRE",
        "",
        f"**Dossier :** {report['dossier_number']}  " ,
        f"**Genere le :** {report['generated_at']}",
        f"**Destine a :** {report['destination']}",
        "",
        "## Patient",
        "",
        f"- Nom : {patient.get('full_name') or 'Non communique'}",
        f"- Age : {patient.get('age') or 'N/A'}",
        f"- Sexe : {patient.get('sex') or 'N/A'}",
        f"- Ville : {patient.get('city') or 'N/A'}",
        f"- Langue : {LANG_FR.get(report['interaction']['language'], report['interaction']['language'])}",
        f"- Mode : {report['interaction']['mode']}",
        "",
        "## Anamnese (propos du patient)",
        "",
        report["anamnese_patient"] or "N/A",
        "",
        "## Symptomes detectes",
        "",
    ]
    for s in report["symptoms_detected"]:
        lines.append(f"- {s['label_fr']} / {s['label_ar']} ({s['id']})")
    if not report["symptoms_detected"]:
        lines.append("- Aucun symptome identifie formellement")
    lines += ["", "## Sante mentale (ecranage DSM-5)", ""]
    if report["mental_health"]:
        for m in report["mental_health"]:
            code = f" [DSM {m['dsm_code']}]" if m.get("dsm_code") else ""
            lines.append(
                f"- {m['label_fr']} / {m['label_ar']}{code} "
                f"- orientation : {m.get('referral') or 'generaliste'}"
            )
    else:
        lines.append("- Aucun ecran positif en sante mentale")
    lines += [
        "",
        "## Evaluation",
        "",
        f"- Intensite : {report['severity']}",
        f"- Duree rapportee : {report['duration'] or 'non precisee'}",
        f"- Vitesse d'urgence : {report['urgency']} - {report['urgency_fr']}",
        f"- Orientation suggeree : {', '.join(report['recommended_specialties'])}",
        "",
        "## Conseils donnes au patient",
        "",
    ]
    for a in report["advice_given"]:
        lines.append(f"- {a}")
    if report["emergency"]:
        lines.append("")
        lines.append("## CONSIGNE URGENCE")
        for n in report["emergency"].get("numbers", []):
            lines.append(f"- {n['number']} : {n['name_fr']}")
    return "\n".join(lines)
