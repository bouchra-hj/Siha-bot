import json
import unicodedata

from ..config import DATA_DIR


def _norm(text: str | None) -> str:
    """Minuscules + suppression des accents (Meknès -> meknès -> meknh? non: 'meknes')."""
    text = (text or "").strip().lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


class DoctorDirectory:
    def __init__(self):
        self.doctors: list[dict] = []
        self.reload()

    def reload(self):
        self.doctors = []
        for path in sorted(DATA_DIR.glob("doctors_*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            items = data.get("doctors", data if isinstance(data, list) else [])
            self.doctors.extend(items)

    def find(self, city: str | None = None, specialties: list[str] | None = None) -> list[dict]:
        city_n = _norm(city)
        specs = [_norm(s) for s in (specialties or []) if _norm(s)]

        def matches(d: dict) -> bool:
            d_city = _norm(d.get("city"))
            if city_n and city_n not in d_city and d_city not in city_n:
                return False
            if specs and _norm(d.get("specialty")) not in specs:
                return False
            return True

        results = [d for d in self.doctors if matches(d)]
        if not results and city_n:
            # Repli : la ville demandee n'a pas de medecin correspondant aux
            # filtres -> on ne laisse JAMAIS l'utilisateur sans proposition.
            results = [d for d in self.doctors if not specs or _norm(d.get("specialty")) in specs]
        return results
