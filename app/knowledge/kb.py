import json

from ..config import DATA_DIR


class KnowledgeBase:
    def __init__(self):
        self.symptoms: dict = {}
        self.combos: dict = {}
        self.meta: dict = {}
        self.reload()

    def reload(self):
        path = DATA_DIR / "symptoms_trilingual.json"
        data = {}
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
        self.meta = data
        self.symptoms = data.get("symptoms", {})
        self.combos = data.get("triage_combos", {})

    def get(self, symptom_id: str):
        return self.symptoms.get(symptom_id, {})
