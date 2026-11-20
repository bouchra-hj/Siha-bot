from dataclasses import dataclass, field

from .normalize import detect_duration, detect_severity, normalize_text, token_forms

NEGATION_TOKENS = {
    "ma", "machi", "mach", "walou", "walo", "bla", "bila", "qalil",
    "pas", "ne", "jamais", "aucun", "aucune", "rien", "no", "not", "never",
}
NEGATION_TOKENS_AR = {"ما", "ماشي", "والو", "بلا"}
NEGATION_TOKENS.update(NEGATION_TOKENS_AR)
SH_SUFFIX = "ش"


@dataclass
class Detection:
    symptom_id: str
    expression: str
    negated: bool = False
    starts: int = 0
    ends: int = 0


@dataclass
class Analysis:
    language: str = "darija"
    symptoms: list = field(default_factory=list)
    severity: str = "NORMAL"
    duration: dict | None = None
    detections: list = field(default_factory=list)


class SymptomDetector:
    def __init__(self, symptoms: dict):
        self.expressions: list[tuple[str, str, tuple[tuple[str, ...], ...]]] = []
        for sym_id, sym in symptoms.items():
            for expr in sym.get("expressions", []):
                norm_tokens = tuple(tuple(token_forms(t)) for t in normalize_text(expr).split())
                if norm_tokens:
                    self.expressions.append((sym_id, expr, norm_tokens))
        self.expressions.sort(key=lambda x: -len(x[2]))

    @staticmethod
    def _is_negated(tokens: list[tuple], index: int) -> bool:
        window_forms = [form for t in tokens[max(0, index - 3): index] for form in t]
        if any(t in NEGATION_TOKENS for t in window_forms):
            return True
        for t in window_forms:
            if len(t) > 2 and t != "mezyan" and t.endswith(SH_SUFFIX):
                return True
        return False

    def analyze(self, text: str, language: str) -> Analysis:
        norm = normalize_text(text)
        toks = [tuple(token_forms(t)) for t in norm.split()]
        findings: list[Detection] = []
        seen = {}
        for sym_id, expr, expr_toks in self.expressions:
            n = len(expr_toks)
            for i in range(len(toks) - n + 1):
                if all(set(a) & set(b) for a, b in zip(toks[i: i + n], expr_toks)):
                    negated = self._is_negated(toks, i)
                    if sym_id not in seen or not negated:
                        seen[sym_id] = Detection(sym_id, expr, negated, i, i + n)
                    break
        findings = list(seen.values())
        active = [d for d in findings if not d.negated]
        return Analysis(
            language=language,
            symptoms=[d.symptom_id for d in active],
            severity=detect_severity(text),
            duration=detect_duration(text),
            detections=findings,
        )
