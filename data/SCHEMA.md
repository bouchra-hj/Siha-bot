# SCHEMA de la base de connaissances (TABIB_DATA_DIR)

## symptoms_trilingual.json

```json
{
  "version": "...",
  "triage_levels": ["SELF_CARE", "CONSULT", "CONSULT_URGENT", "EMERGENCY"],
  "triage_combos": {
    "chest_pain+dyspnoea": "EMERGENCY"
  },
  "symptoms": {
    "<symptom_id>": {
      "label": {"fr": "...", "ar": "...", "darija": "..."},
      "expressions": ["راسي كيوجعني", "wje3 f rassi", "mal de tete"],
      "followups": [{"darija": "سؤال؟", "ar": "سؤال؟", "fr": "Question ?"}],
      "advice": {
        "modern": {"darija": ["..."], "fr": ["..."]},
        "traditional": {"darija": ["..."], "fr": ["..."]}
      },
      "specialties": ["generaliste", "cardiologie"],
      "base_urgency": "CONSULT"
    }
  }
}
```

- `expressions` : toutes les variantes dialectales/litterales ; le matching se fait apres normalisation (hamza, tachkeel, arabizi 3/7/9, accents francais, حروف الجر مثل بال/فال/ال).
- `triage_combos` : deux symptomes ou plus ensemble elevent le niveau d'urgence.
- `base_urgency` : SELF_CARE < CONSULT < CONSULT_URGENT < EMERGENCY. Une intensite "شديد/بزاف/severe" eleve le niveau d'un cran.
- `id` : minuscules latin avec underscores.

## emergency.json

```json
{
  "country": "Maroc",
  "numbers": [{"name_fr": "Protection civile / SAMU", "number": "150"}],
  "emergency_trigger_expressions": ["فقدان الوعي"],
  "emergency_trigger_symptoms": ["loss_of_consciousness"],
  "emergency_header": {"darija": "...", "ar": "...", "fr": "..."}
}
```

## doctors_*.json (prefix `doctors_`)

```json
{
  "doctors": [
    {"id": "D001", "full_name": "Dr. ...", "specialty": "generaliste",
     "city": "Casablanca", "address": "...", "phone": "+212..."}
  ]
}
```
