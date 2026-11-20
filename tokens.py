# -*- coding: utf-8 -*-
"""Multilingual strings for Siha-bot (ar / fr / darija)."""

STRINGS = {
    "ar": {
        "welcome": (
            "مرحباً بك في سيها-بوت، مساعدك الصحي 🩺\n"
            "يمكنك وصف الأعراض وسأقدم لك نصيحة أولية.\n"
            "استعمل /help لعرض الأوامر."
        ),
        "help": (
            "الأوامر المتوفرة:\n"
            "/start – بدء المحادثة\n"
            "/lang – تغيير اللغة\n"
            "/symptoms – وصف الأعراض\n"
            "/advice – نصيحة صحية عامة\n"
            "/help – عرض هذا النص"
        ),
        "lang_prompt": "اختر لغة: /lang ar · /lang fr · /lang darija",
        "lang_set": "✅ تم تغيير اللغة إلى العربية.",
        "symptoms_prompt": "اكتب الأعراض التي تشعر بها وسأوجهك مبدئياً.",
        "symptoms_saved": "✅ تم تسجيل الأعراض.",
        "advice": (
            "نصيحة صحية: اشرب ماء بزاف، نم مبكر، وتحرك كل يوم.\n"
            "⚠️ هادشي ماشي بديل على استشارة طبيب."
        ),
        "disclaimer": "⚠️ هذا المساعد لا يقدم تشخيصاً طبياً. راجع طبيباً عند الحاجة.",
        "unknown": "لم أفهم الرسالة. استعمل /help لعرض الأوامر.",
        "kb_title": "تحليل مبدئي لأعراضك:",
        "kb_none": "لم أتعرف على هذه الأعراض. راجع طبيباً للحصول على تشخيص دقيق.",
    },
    "fr": {
        "welcome": (
            "Bienvenue sur Siha-bot, votre assistant santé 🩺\n"
            "Décrivez vos symptômes et je vous donne un premier conseil.\n"
            "Tapez /help pour voir les commandes."
        ),
        "help": (
            "Commandes disponibles :\n"
            "/start – démarrer\n"
            "/lang – changer de langue\n"
            "/symptoms – décrire ses symptômes\n"
            "/advice – conseil santé du jour\n"
            "/help – afficher ce message"
        ),
        "lang_prompt": "Choisissez une langue : /lang ar · /lang fr · /lang darija",
        "lang_set": "✅ Langue changée : français.",
        "symptoms_prompt": "Décrivez vos symptômes, je vous oriente dans un premier temps.",
        "symptoms_saved": "✅ Symptômes enregistrés.",
        "advice": (
            "Conseil santé : buvez de l'eau, dormez suffisamment, bougez chaque jour.\n"
            "⚠️ Ceci ne remplace pas un avis médical."
        ),
        "disclaimer": "⚠️ Cet assistant ne pose aucun diagnostic. Consultez un médecin.",
        "unknown": "Message non compris. Tapez /help pour les commandes.",
        "kb_title": "Première analyse de vos symptômes :",
        "kb_none": "Symptômes non reconnus. Consultez un médecin pour un diagnostic précis.",
    },
    "darija": {
        "welcome": (
            "مرحبا بيك ف سيها-بوت، المساعد الصحي ديالك 🩺\n"
            "قول ليا شنو كيحسسك ونجاوبك بنصيحة أولية.\n"
            "كتب /help باش تشوف الأوامر."
        ),
        "help": (
            "الأوامر:\n"
            "/start – نبدا\n"
            "/lang – بدل اللغة\n"
            "/symptoms – وصف الأعراض\n"
            "/advice – نصيحة صحية\n"
            "/help – هاد الرسالة"
        ),
        "lang_prompt": "ختار اللغة: /lang ar · /lang fr · /lang darija",
        "lang_set": "✅ تبديلت اللغة للدارجة.",
        "symptoms_prompt": "كتب شنو كيحسسك وباش نوجهك من الأول.",
        "symptoms_saved": "✅ تسجل الأعراض.",
        "advice": (
            "نصيحة: شرب الما بزاف، نتا عسير، وحرك راسك كل نهار.\n"
            "⚠️ هادي ماشي بديل على الطبيب."
        ),
        "disclaimer": "⚠️ هاد المساعد مكيديرش تشخيص. امشي لعند طبيب إلا ضروري.",
        "unknown": "مفهمتش. كتب /help باش تشوف الأوامر.",
        "kb_title": "تحليل أولي للأعراض ديالك:",
        "kb_none": "مفهمتش هاد الأعراض. امشي لعند طبيب باش يدير تشخيص.",
    },
}

KEYWORDS = {
    "ar": {"fievre": ["حمى", "سخانة"], "toux": ["كحة", "سعال"], "douleur": ["ألم", "وجع"]},
    "fr": {"fievre": ["fievre", "févre", "température"], "toux": ["toux", "tousse"], "douleur": ["douleur", "mal"]},
    "darija": {"fievre": ["سخانة", "سخونية"], "toux": ["كحة", "كاح"], "douleur": ["وجع", "كيوجع"]},
}

KEYWORD_ADVICE = {
    "fievre": {
        "ar": "عندك حمى: ارتاح، اشرب سوائل، وراقب درجة الحرارة. إذا تجاوزت 39 درجة راجع طبيباً.",
        "fr": "Fièvre : reposez-vous, hydratez-vous, surveillez la température. Au-delà de 39°C, consultez.",
        "darija": "عندك سخانة: راح، شرب الما بزاف، وراقب الدرج. إلا فات 39 سير عند الطبيب.",
    },
    "toux": {
        "ar": "لكحة: استعمل عسل وماء دافئ، وتجنب الغبار. إذا استمرت أسبوعاً راجع طبيباً.",
        "fr": "Toux : miel et eau tiède, évitez la poussière. Si elle dure plus d'une semaine, consultez.",
        "darija": "كحة: عسل مع ما سخون، وبعيد علا الغبرة. إلا باقات جمعة سير عند الطبيب.",
    },
    "douleur": {
        "ar": "ألم: حدد مكانه بالضبط عبر /symptoms. أي ألم حاد أو مستمر يستدعي طبيباً.",
        "fr": "Douleur : précisez sa localisation dans /symptoms. Toute douleur vive ou persistante impose un médecin.",
        "darija": "وجع: حدد فين كيدم بالضبط. أي وجع قوي أو مستمر خاصو طبيب.",
    },
}
