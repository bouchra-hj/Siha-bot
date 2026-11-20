import re
import unicodedata

AR_DIACRITICS = re.compile(r"[\u064B-\u0652\u0640\u0670\u06D6-\u06ED]")
AR_SCRIPT = re.compile(r"[\u0600-\u06FF]")
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
ALEF_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ة": "ه", "ئ": "ي", "ؤ": "و",
})
FR_ACCENT_CHARS = list("àâçéèêëîïôùûüÿœæÉÈÊÀÇ")
FR_ACCENT_REPL = ["a", "a", "c", "e", "e", "e", "e", "i", "i", "o", "u", "u", "u", "y", "oe", "ae", "E", "E", "E", "A", "C"]
FR_ACCENTS = {ord(c): r for c, r in zip(FR_ACCENT_CHARS, FR_ACCENT_REPL)}
PUNCT = re.compile(r"[^\w\u0600-\u06FF]+")
SPACES = re.compile(r"\s+")

LATIN_DIGIT_MAP = {"7": "h", "3": "a", "9": "q", "5": "kh", "2": "a", "6": "t", "4": "th", "8": "h"}

SEVERITY_HIGH = {
    "ktir", "bezzaf", "bzaf", "bzzaf", "بزاف", "قاسح", "قاسحة", "شديد", "شقية", "حاد", "قوي",
    "unbearable", "unbearabl", "severe", "intense", "forte", "violente", "terrible", "atroc",
    "kuwiya", "bhal ljbal",
}
SEVERITY_LOW = {
    "chwiya", "chwaya", "شوية", "خفيف", "خفيفة", "leger", "legere", "petite", "faible", "mntasib",
}

DURATION_UNITS_FR_TOK = {
    "hour": ["ساعة", "سواعد", "سا", "sa3a", "sa3at", "swaye3", "heure", "heures", "h"],
    "day": ["يوم", "أيام", "نهار", "أيام", "nhar", "nyam", "jour", "jours", "day", "days"],
    "week": ["أسبوع", "اسبوع", "أسابيع", "سيمانة", "simana", "simanat", "semaine", "semaines", "week"],
    "month": ["شهر", "شهور", "chhar", "chher", "mois", "month"],
    "year": ["عام", "سنة", "سنين", "3am", "3am", "sana", "snin", "an", "ans", "year"],
}
DURATION_CUES = ["منذ", "من عاد", "من", "اللي فات", "depuis", "since", "hadi chhar", "ghadi"]
DURATION_CUES.sort(key=len, reverse=True)


def _replace_arabizi_digits(text: str) -> str:
    chars = list(text)
    for i, ch in enumerate(chars):
        if ch in LATIN_DIGIT_MAP:
            before = i > 0 and chars[i - 1].isalpha()
            after = i + 1 < len(chars) and chars[i + 1].isalpha()
            if before or after:
                chars[i] = LATIN_DIGIT_MAP[ch]
    return "".join(chars)


AR_PUNCT = {ord(c): " " for c in "\u060C\u061B\u061F\u066D\u00AB\u00BB\u201C\u201D\u2026"}


def normalize_text(text: str, map_arabizi_digits: bool = True) -> str:
    s = text.lower().strip()
    s = s.translate(AR_PUNCT)
    s = s.translate(AR_DIGITS)
    s = "".join(ch for ch in unicodedata.normalize("NFKC", s) if not AR_DIACRITICS.match(ch))
    s = s.translate(ALEF_MAP)
    s = s.translate(FR_ACCENTS)
    if map_arabizi_digits:
        s = _replace_arabizi_digits(s)
    s = PUNCT.sub(" ", s)
    s = SPACES.sub(" ", s).strip()
    return s


def tokens(text: str) -> list[str]:
    return normalize_text(text).split()


def detect_severity(text: str) -> str:
    norm = normalize_text(text)
    for w in SEVERITY_HIGH:
        if w in norm:
            return "SEVERE"
    for w in SEVERITY_LOW:
        if w in norm:
            return "MILD"
    return "NORMAL"


DURATION_UNITS = {
    "hour": ["ساعه", "سواعد", "sa3a", "sa3at", "swaye3", "heure", "heures"],
    "day": ["يوم", "ايام", "نهار", "nhar", "nyam", "jour", "jours", "day", "days"],
    "week": ["اسبوع", "اسابيع", "سيمانه", "simana", "simanat", "semaine", "semaines", "week"],
    "month": ["شهر", "شهور", "chhar", "chher", "mois", "month"],
    "year": ["عام", "سنه", "سنين", "3am", "sana", "snin", "ans", "years"],
}


def detect_duration(text: str):
    s = normalize_text(text, map_arabizi_digits=False)
    words_by_unit = [(w, unit) for unit, words in DURATION_UNITS.items() for w in words]
    words_by_unit.sort(key=lambda x: -len(x[0]))
    unit_alt = "|".join(re.escape(w) for w, _ in words_by_unit)
    cue_alt = "|".join(re.escape(c) for c in DURATION_CUES)
    match = re.search(rf"(?:(?:{cue_alt})\s*)?(\d+)\s*(?:{unit_alt})", s)
    if not match:
        match = re.search(rf"(?:{cue_alt})\s*(?:{unit_alt})", s)
        if not match:
            return None
    n_str = (match.group(1) or "1").strip() if "(" in s else "1"
    match_strict = re.search(rf"(?:(?:{cue_alt})\s*)?(\d+)\s*(?:{unit_alt})", s)
    n_str = (match_strict.group(1) or "1").strip() if match_strict else "1"
    n = int(n_str) if n_str.isdigit() else 1
    span = match.group(0).strip()
    unit = "day"
    for w, u in words_by_unit:
        if re.search(re.escape(w), span):
            unit = u
            break
    return {"value": n, "unit": unit, "text": span}


AR_PREFIXES = ["بال", "فال", "كال", "لل", "ال", "و", "ب", "ف", "ك", "ل"]


def strip_ar_prefixes(token: str) -> str:
    if not any("\u0600" <= c <= "\u06FF" for c in token):
        return token
    changed = True
    while changed:
        changed = False
        for p in AR_PREFIXES:
            if len(token) > len(p) + 1 and token.startswith(p):
                token = token[len(p):]
                changed = True
    return token


def token_forms(token: str) -> tuple[str, ...]:
    return (token, strip_ar_prefixes(token))
