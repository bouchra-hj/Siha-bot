import json

from ..config import DATA_DIR
from .normalize import normalize_text


class EmergencyService:
    def __init__(self, config: dict | None = None):
        if config is None:
            path = DATA_DIR / "emergency.json"
            config = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.numbers = config.get("numbers", [])
        self.header = config.get("emergency_header", {})
        self.expressions = [
            tuple(normalize_text(e).split()) for e in config.get("emergency_trigger_expressions", [])
        ]
        self.expressions = [tuple(t) for t in self.expressions if t]
        self.symptom_ids = config.get("emergency_trigger_symptoms", [])

    def triggered(self, text: str, detected_ids: list[str]) -> dict | None:
        norm_tokens = normalize_text(text).split()
        for expr_toks in self.expressions:
            n = len(expr_toks)
            for i in range(len(norm_tokens) - n + 1):
                if tuple(norm_tokens[i: i + n]) == expr_toks:
                    return {"reason_expr": " ".join(expr_toks), "numbers": self.numbers}
        for sid in detected_ids:
            if sid in self.symptom_ids:
                return {"reason_symptom": sid, "numbers": self.numbers}
        return None

    def header_text(self, lang: str) -> str:
        return self.header.get(lang, self.header.get("darija", ""))
