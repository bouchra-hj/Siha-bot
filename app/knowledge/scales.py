# -*- coding: utf-8 -*-
"""Echelles cliniques PHQ-9 (depression) et GAD-7 (anxiete).

Challenge SAHABOT : les questionnaires valides (utilises par les medecins)
se remplissent "naturellement" pendant la conversation — chaque message du
patient (evidence : extrait + terme clinique detecte) est mappe sur les items
des echelles. Aucune questionnaire fastidieux a remplir pour le patient.

Seuils officiels :
- PHQ-9 (0-27) : 0-4 minimale, 5-9 legere, 10-14 moderee,
  15-19 moderee-severe, 20-27 severe
- GAD-7 (0-21) : 0-4 minimale, 5-9 legere, 10-14 moderee, 15-21 severe

IMPORTANT : score ESTIMATIF de pre-triage — PAS un diagnostic. Le medecin
passera les echelles completes en consultation.
"""
from __future__ import annotations

PHQ9_ITEMS = {
    1: "Anhedonie — peu d'interet / de plaisir",
    2: "Humeur deprimee, tristesse, desespoir",
    3: "Troubles du sommeil",
    4: "Fatigue / manque d'energie",
    5: "Appetit change (perte ou exces)",
    6: "Sentiment d'echec / de culpabilite",
    7: "Difficulte de concentration",
    8: "Agitation ou ralentissement visible",
    9: "Pensees de mort / idees suicidaires",
}

GAD7_ITEMS = {
    1: "Nervosite, anxiete, tension",
    2: "Inquietude non controlable",
    3: "Inquietude excessive sur tout",
    4: "Difficulte a se detendre",
    5: "Agitation, impossibilite de rester tranquille",
    6: "Irritabilite / agacement",
    7: "Crainte que quelque chose de terrible arrive",
}

# mapping element clinique detecte -> (echelle, item, poids si chronique>=2 semaines)
# ids = app/symptoms_trilingual.json + app/mental_health.json + topics dialogue_tree
SYMPTOM_MAP = {
    # somatiques lies a la depression
    "insomnia": ("phq9", 3, 2, 1),
    "appetite_loss": ("phq9", 5, 2, 1),
    "fatigue": ("phq9", 4, 2, 1),
    "cephalalgia": ("gad7", 1, 1, 0),  # tension -> nervosite (poids faible)
    # troubles sante mentale
    "mh_depression": ("phq9", 2, 2, 1),
    "mh_anxiety": ("gad7", 1, 2, 1),
    "mh_panic": ("gad7", 4, 2, 1),
    "mh_phobie_sociale": ("gad7", 7, 2, 1),
    "mh_toc": ("gad7", 2, 2, 1),
    "mh_ptsd": ("gad7", 3, 2, 1),
    "mh_insomnie": ("phq9", 3, 2, 1),
    "mh_bipolaire": ("gad7", 5, 1, 0),
    "mh_tca": ("phq9", 5, 1, 0),
}

PHQ9_SEVERITY = [(0, 4, "Minimale"), (5, 9, "Legere"), (10, 14, "Moderee"),
                 (15, 19, "Moderee-severe"), (20, 27, "Severe")]
GAD7_SEVERITY = [(0, 4, "Minimale"), (5, 9, "Legere"), (10, 14, "Moderee"),
                 (15, 21, "Severe")]


def _category(total: int, table) -> str:
    for lo, hi, name in table:
        if lo <= total <= hi:
            return name
    return table[-1][2]


def _chronique_longs(duration: dict | None, texts: str) -> bool:
    """Duree >= 2 semaines ? (reponse de l'arbre de dialogue / propos patient)"""
    blob = ""
    if duration:
        unit = str(duration.get("unit", "") or "")
        blob += unit + " "
        try:
            if int(duration.get("value", 0)) * (unit == "mois" and 4) >= 2:
                return True
        except (TypeError, ValueError):
            pass
    blob += texts
    markers = ["semaine", "semaines", "mois", "annee", "annees",
               "شهر", "شهور", "سيمان", "أسبوع", "سنة", "عام",
               "simana", "simane", "chhar", "chher", "sana", "3m"]
    return any(m in blob.lower() for m in markers)


def compute_scales(evidence: list[dict], duration: dict | None = None,
                   crisis: bool = False) -> dict:
    """evidence : [{'terms': [id_clinique, ...], ...}] provenant de la conversation.
    Retourne {'phq9': {...}, 'gad7': {...}} avec items, total et severite."""
    phq_items = {i: 0 for i in PHQ9_ITEMS}
    gad_items = {i: 0 for i in GAD7_ITEMS}
    chronique = _chronique_longs(duration, " ".join(
        (e.get("text") or "") for e in evidence))
    for ev in evidence or []:
        for term in ev.get("terms", []):
            cfg = SYMPTOM_MAP.get(term)
            if not cfg:
                continue
            scale, item, poids_chronique, poids_aigu = cfg
            poids = poids_chronique if chronique else max(poids_aigu, 1)
            target = phq_items if scale == "phq9" else gad_items
            target[item] = max(target[item], poids)
    if crisis:
        phq_items[9] = 3  # pensees de mort : item 9 a sa valeur maximale
    phq_total = sum(phq_items.values())
    gad_total = sum(gad_items.values())
    return {
        "phq9": {"items": phq_items, "total": phq_total,
                 "category": _category(phq_total, PHQ9_SEVERITY),
                 "items_labels": PHQ9_ITEMS},
        "gad7": {"items": gad_items, "total": gad_total,
                 "category": _category(gad_total, GAD7_SEVERITY),
                 "items_labels": GAD7_ITEMS},
        "estimation": True,  # score estimatif, PAS un diagnostic
    }
