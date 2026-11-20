from datetime import datetime, timezone

URGENCY_FR = {
    "SELF_CARE": "Legere - conseils a domicile, surveillance",
    "CONSULT": "A examiner - consulter un medecin generaliste",
    "CONSULT_URGENT": "Urgence moderee - consultation sous 24h",
    "EMERGENCY": "Urgence vitale - soins immediats",
}

LANG_FR = {"darija": "Darija (arabe marocain)", "ar": "Arabe", "fr": "Francais"}


def build_report(session, kb) -> dict:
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
        "destination": "medecin generaliste" if destination == "generaliste" else f"medecin specialiste ({destination})",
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
