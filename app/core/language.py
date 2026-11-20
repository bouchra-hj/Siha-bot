import re

AR_SCRIPT = re.compile(r"[\u0600-\u06FF]")

DARIJA_MARKERS_AR = [
    "كين", "ديال", "بزاف", "واش", "غادي", "ماشي", "كنت", "عندي", "كاين", "دابا",
    "كيوجع", "كنحس", "شحال", "شنو", "غير", "نقدر", "كتقدر", "ليا",
]
DARIJA_MARKERS_LAT = [
    "wje3", "kaywje3", "kayjouni", "kanchouf", "kanhess", "kanhess", "3ndi", "3andi",
    "wah", "daba", "wach", "wach", "kifash", "kifach", "bghit", "zwin", "mezyan", "mzyan",
    "ktir", "bezzaf", "bzaf", "chwiya", "chwaya", "dyal", "dial", "ghadi", "kant", "kn9der",
    "w", "9lila", "chhal", "chnou", "goul", "7it", "wach",
]
FRENCH_STOPWORDS = {
    "je", "tu", "il", "elle", "nous", "vous", "le", "la", "les", "un", "une", "des", "du",
    "de", "et", "est", "ai", "as", "avec", "depuis", "mal", "pas", "mon", "ma", "mes", "suis",
    "fait", "ce", "cette", "que", "qui", "pour", "dans", "sur", "plus", "tres", "avoir", "jai",
}


def detect_language(text: str) -> str:
    ar_chars = len(AR_SCRIPT.findall(text))
    letters = len(re.findall(r"\S", text)) or 1
    if ar_chars / letters > 0.25:
        norm = text.lower()
        if any(m in norm for m in DARIJA_MARKERS_AR):
            return "darija"
        return "ar"
    tokens_ = re.findall(r"[a-z']+", text.lower())
    fr_score = sum(1 for t in tokens_ if t in FRENCH_STOPWORDS)
    dz_score = sum(1 for m in DARIJA_MARKERS_LAT if any(m == t or t.startswith(m) for t in tokens_))
    if " " in text.strip() and not tokens_:
        return "darija"
    return "darija" if dz_score >= fr_score and dz_score > 0 else ("fr" if fr_score > 0 else "darija")
