LEVELS = ["SELF_CARE", "CONSULT", "CONSULT_URGENT", "EMERGENCY"]


def _join_combo(ids: list[str]) -> list[str]:
    return list(ids)


def compute_urgency(kb, analysis, emergency_flag: dict | None = None):
    reasons = []
    if emergency_flag:
        reasons.append("emergency trigger: " + str(emergency_flag))
        return "EMERGENCY", reasons
    level = 0
    detected = set(analysis.symptoms)
    for sid in detected:
        base = kb.symptoms.get(sid, {}).get("base_urgency", "SELF_CARE")
        if LEVELS.index(base) > level:
            level = LEVELS.index(base)
    if analysis.severity == "SEVERE" and level < 3:
        if level < 2:
            level += 1
            reasons.append("severe intensity reported")
    combos = kb.combos or {}
    detected_sorted = sorted(detected)
    for key, target in combos.items():
        parts = sorted(key.split("+"))
        if parts and all(p in detected_sorted for p in parts):
            t = LEVELS.index(target)
            if t > level:
                level = t
                reasons.append("dangerous combination: " + key)
    return LEVELS[level], reasons
