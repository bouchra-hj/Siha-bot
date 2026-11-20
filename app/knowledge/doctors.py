import json

from ..config import DATA_DIR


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
        city_n = (city or "").strip().lower()
        specs = [(s or "").strip().lower() for s in (specialties or [])]
        results = []
        for d in self.doctors:
            if city_n and (d.get("city") or "").lower() != city_n:
                continue
            if specs and (d.get("specialty") or "").lower() not in specs:
                continue
            results.append(d)
        return results
