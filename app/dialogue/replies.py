TEMPLATES = {
    "darija": {
        "greeting": "السلام عليكم {name}! أنا مساعد طبي ذكي. شنو كيوجع ليك؟ شنو عندك من أعراض؟",
        "ask_open": "شنو كتّحس؟ صيفط ليا الأعراض اللي عندك (وجع، سخانة، دوخة...).",
        "ask_followup": "{question}",
        "emergency_line": "هادي حالة مستعجلة! عيّط دغيا: {numbers}",
        "triage_emergency": "النتيجة: الحالة ديالك كتبدّي مستعجلة.",
        "triage_consult_urgent": "النتيجة: خاصك تشوف طبيب بسرعة (داخل 24 ساعة).",
        "triage_consult": "النتيجة: ننصحك تشوف طبيب عام (généraliste) فأقرب وقت.",
        "triage_self_care": "النتيجة: الوضع كيبان خفيف. هاد النصائح ممكن تعاونك.",
        "advice_modern": "نصائح طبية: {items}",
        "advice_traditional": "علاجات تقليدية مغربية معروفة: {items}",
        "note_doctor": "ملاحظة: هاد النصائح ما كتعوّضش رأي الطبيب.",
        "doctors_line": "أطباء مقترحين ف{city}: {items}",
        "doctors_none": "ما لقيتش أطباء فقاعدة البيانات دابا لمدينة {city}.",
        "report_ready": "دوّرت ليك rapport رقم {dossier} موجّه للطبيب. التطبيق نقدر يعرضو ويبعثو للطبيب.",
        "closing": "نقدر نعاونك أي وقت. سلامة!",
        "recheck": "دوّرت التحليل من جديد حسب اللي قلتي: {symptoms}.",
        "unknown": "مدّي شي تفاصيل أخرى: منذ شحال بدأت ليك، وواش عندك أعراض أخرى؟",
    },
    "ar": {
        "greeting": "السلام عليكم {name}! أنا مساعد طبي ذكي. ما الذي يزعجك؟ ما هي أعراضك؟",
        "ask_open": "ما تشعر به؟ أرسل لي الأعراض التي تعاني منها (ألم، حمى، دوار...).",
        "ask_followup": "{question}",
        "emergency_line": "هذه حالة طارئة! اتصل فورًا: {numbers}",
        "triage_emergency": "النتيجة: حالتك تبدو طارئة.",
        "triage_consult_urgent": "النتيجة: يجب أن ترى الطبيب سريعًا (في 24 ساعة).",
        "triage_consult": "النتيجة: ينصح بمراجعة طبيب عام في أقرب وقت.",
        "triage_self_care": "النتيجة: يبدو الوضع خفيفًا. هذه النصائح قد تساعدك.",
        "advice_modern": "نصائح طبية: {items}",
        "advice_traditional": "علاجات تقليدية مغربية معروفة: {items}",
        "note_doctor": "ملاحظة: هذه النصائح لا تعوض رأي الطبيب.",
        "doctors_line": "أطباء مقترحون في {city}: {items}",
        "doctors_none": "لم أجد أطباء في قاعدة البيانات حاليًا لمدينة {city}.",
        "report_ready": "أعددت لك تقريرًا برقم {dossier} موجهًا للطبيب. يمكن للتطبيق عرضه وإرساله للطبيب.",
        "closing": "أنا هنا لمساعدتك دائمًا. مع السلامة!",
        "recheck": "أعدت التحليل بناءً على ما قلته: {symptoms}.",
        "unknown": "أعطني تفاصيل أخرى: منذ متى بدأت الأعراض، وهل عندك أعراض أخرى؟",
    },
    "fr": {
        "greeting": "Bonjour {name} ! Je suis votre assistant medico-intelligent. Que ressentez-vous ? Quels sont vos symptomes ?",
        "ask_open": "Que ressentez-vous ? Decrivez vos symptomes (douleur, fievre, vertiges...).",
        "ask_followup": "{question}",
        "emergency_line": "C'est une urgence ! Appelez immedialement : {numbers}",
        "triage_emergency": "Resultat : votre situation semble etre une urgence.",
        "triage_consult_urgent": "Resultat : consultez un medecin en urgence (dans 24h).",
        "triage_consult": "Resultat : consultez un medecin generaliste au plus vite.",
        "triage_self_care": "Resultat : situation legere a priori. Ces conseils peuvent aider.",
        "advice_modern": "Conseils medicaux : {items}",
        "advice_traditional": "Remedes traditionnels marocains connus : {items}",
        "note_doctor": "Remarque : ces conseils ne remplacent pas l'avis d'un medecin.",
        "doctors_line": "Medecins suggerees a {city} : {items}",
        "doctors_none": "Aucun medecin trouve dans la base pour {city}.",
        "report_ready": "J'ai prepare un rapport (rapport medical) numero {dossier} destine au medecin. L'application peut l'afficher et le transmettre.",
        "closing": "Je reste disponible. Bon retablissement !",
        "recheck": "Re-analyse selon vos mots : {symptoms}.",
        "unknown": "Donnez-moi plus de details : depuis combien de temps et avez-vous d'autres symptomes ?",
    },
}

FALLBACK = ["darija", "ar", "fr"]


def template(lang: str, key: str) -> str:
    for l in [lang] + FALLBACK:
        table = TEMPLATES.get(l, {})
        if key in table:
            return table[key]
    return TEMPLATES["darija"].get(key, key)


def localized(obj: dict | None, lang: str) -> str:
    if not obj:
        return ""
    for l in [lang] + FALLBACK:
        val = obj.get(l)
        if val:
            return val
    return ""
