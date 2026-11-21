# -*- coding: utf-8 -*-
"""Ajoute les arbres contextuels des 5 troubles les plus frequents
(panic, phobie sociale, insomnie, TOC, PTSD) a data/dialogue_tree.json.
Style anamnese reelle : la question suivante depend de la reponse,
avec ack empathiques en darija/fr/ar et tags 'topic' pour la file V6.
"""
import json

PATH = "data/dialogue_tree.json"
d = json.load(open(PATH, encoding="utf-8"))
trees = d.setdefault("trees", {})


def node(q, branches, topic=None):
    n = {"q": q, "branches": branches}
    if topic:
        n["topic"] = topic
    return n


# ---------------- mh_panic (F41.0) ----------------
trees["mh_panic"] = {
    "start": "first",
    "nodes": {
        "first": node(
            {
                "darija": "شكرا ليك على الثقة. هاد النوبة اللي جات ليك: جاتك فجأة بلا سبب واضح، ولا كان شي حاجة قبلها (سوق مزدحم، مشكل، حضرة)؟",
                "fr": "Merci de votre confiance. Cette crise est-elle survenue soudainement, sans raison claire, ou apres un declencheur (foule, souci, reunion) ?",
                "ar": "شكرًا لثقتك. هذه النوبة: جاءت فجأة دون سبب واضح، أم بعد محفّز (زحام، مشكلة، اجتماع)؟",
            },
            [
                {"any": ["فجأة", "بلا سبب", "بشكون عاير", "suden", "brk", "فجائي"], "next": "intensity",
                 "ack": {"darija": "هاد النوبات الفجائية ماشي غباء ولا ضعف — الجسم كيرفض الحمل.", "fr": "Ces crises soudaines ne sont ni de la folie ni de la faiblesse.", "ar": "هذه النوبات المفاجئة ليست جنونًا ولا ضعفًا."}},
                {"any": ["سوق", "زدحام", "الحضرة", "قبلها", "بسبب", "declencheur", "foule", "travail"], "next": "intensity",
                 "ack": {"darija": "فهمتك — الجسم ديالك وصل للحد.", "fr": "Je comprends, votre corps a atteint sa limite.", "ar": "فهمتك، جسدك بلغ حدّه."}},
                {"default": True, "next": "intensity",
                 "ack": {"darija": "تصير كيوقع، نراجعو الوضع بجوج.", "fr": "Peu importe, reparcourons ensemble.", "ar": "أي شكل كان، نتتبع الوضع معًا."}},
            ],
        ),
        "intensity": node(
            {
                "darija": "فوقتها، شنو حسيتي؟ كيقلب القلب كيلب بزاف، لله جانتو كيرقد بيك، خوف كتموت، ولا زلزال فالجسم والعرق؟",
                "fr": "Pendant la crise : coeur qui s'emballe, sensation d'etouffer ou de mourir, tremblements et sueurs ?",
                "ar": "أثناءها: قلب يتسارع بشدة، أخدود أو شعور بالاختناق، رجفة وعرق؟",
            },
            [{"default": True, "next": "freq"}],
            topic="crise",
        ),
        "freq": node(
            {
                "darija": "شحال ديال المرات وقعت ليك هاد النوبة فالشهر الأخير؟ مرات، ولا أكثر من 3 مرات؟",
                "fr": "Combien de crises avez-vous eues le mois dernier ?Quelques-unes ou plus de trois ?",
                "ar": "كم مرة حدثت لك هذه النوبة خلال الشهر الماضي؟ بضع مرات أم أكثر من ثلاث؟",
            },
            [
                {"any": ["3", "ثلاثة", "trois", "بزاف", "كل شهر", "chaque"], "next": "peur",
                 "ack": {"darija": "هادشي كيدير فيك أن الحياة تبدل.oga معاك فكرة واضحة.", "fr": "Cela vous donne l'impression que tout change. Bien noté.", "ar": "هذا يجعلك تشعر أن كل شيء تغيّر. مسجّل جيدًا."}},
                {"default": True, "next": "peur"},
            ],
            topic="frequance",
        ),
        "peur": node(
            {
                "darija": "وبعدها: بديتي كتخاف توقع فيها نوبة خرى، ولا كتجنبو أماكن ببساطة حسيتهم خطير؟",
                "fr": "Ensuite : craignez-vous une nouvelle crise, ou evitez des lieux que vous jugez risques ?",
                "ar": "وبعدها: هل بدأت تخاف من نوبة أخرى، أو تتجنب أماكن تعتبرها خطرة؟",
            },
            [{"default": True, "next": "evitement", "ack": {"darija": "هاد الخوف من الخوف هو مركز المشكل، وحسن أنك اكتشفتيه دابا.", "fr": "Cette peur de la peur est au centre du probleme — vous avez bien fait de la nommer.", "ar": "هذا الخوف نفسه هو قلب المشكلة، من حسن الحظ أنكتشفتيه الآن."}}],
            topic="peur_apprehension",
        ),
        "evitement": node(
            {
                "darija": "آخر نقطة مهمة: واش هاد الخوف بدا كيمنعك تخرج من الدار، تسافر بلا مرافقة، ولا تخدم حضور بشويش؟",
                "fr": "Dernier point important : ce trouble vous empeche-t-il de sortir, de voyager seul ou d'aller au travail ?",
                "ar": "أخيرًا: هل يمنعك هذا الخوف من الخروج، السفر دون مرافق، أو العمل بانتظام؟",
            },
            [{"default": True, "next": None}],
            topic="impact",
        ),
    },
}

# ---------------- mh_phobie_sociale (F40.1) ----------------
trees["mh_phobie_sociale"] = {
    "start": "situ",
    "nodes": {
        "situ": node(
            {
                "darija": "هاد الرهاب الاجتماعي: كتوقع فحالة وحدة بالضبط (هضرة قدام عامة الناس)، ولا فغالبية الحالات اللي فيها ناس كيراقبو؟",
                "fr": "Cette peur sociale : dans une situation precisee (parler en public) ou dans la plupart des situations ou l'on vous observe ?",
                "ar": "هذا الرهاب الاجتماعي: في حالة واحدة فقط (التحدث أمام الناس)، أم في معظم الحالات التي يراقبك فيها الآخرون؟",
            },
            [
                {"any": ["وحدة", "هضرة قدام", "قدام الناس", "presenta", "presentation", "public"], "next": "corps"},
                {"default": True, "next": "corps"},
            ],
        ),
        "corps": node(
            {
                "darija": "وقتها: شنو كيوقع ليك؟ القلب كيقلب، صوت كيتزلزل، الوجه الحمار (كيحمر قدام الناس كيلاحظو)؟",
                "fr": "Sur place : coeur qui accelere, voix tremblante, rougeur du visage que vous craignez qu'on remarque ?",
                "ar": "عند وقوعها: تسارع القلب، ارتجاف الصوت، احمرار الوجه تخشى أن ينتبه له الآخرون؟",
            },
            [{"default": True, "next": "evite"}],
            topic="somatique",
        ),
        "evite": node(
            {
                "darija": "واش بديتي كتجنب دروس، خدمة، ولا مناسبات كتضطري فيهي تهضر قدام الناس؟",
                "fr": "Evitez-vous depuis des cours, un travail ou des moments obligatoires de parler devant les gens ?",
                "ar": "هل بدأت تجنّب دروسًا أو عملًا أو مناسبات تتوجب عليك الحديث أمام الناس؟",
            },
            [{"default": True, "next": None}],
            topic="impact",
        ),
    },
}

# ---------------- mh_insomnie (F51.0) ----------------
trees["mh_insomnie"] = {
    "start": "type",
    "nodes": {
        "type": node(
            {
                "darija": "هاد النوم اللي مكسور: شكون فيهم حصلك — كتصعّب تفركس (تدخل فالنوم)، كتفركس وتفيض وسط الليل، ولا كتفيض بكري وما كتقدرش ترجع ترقد؟",
                "fr": "Ce sommeil casse : endormissement difficile, reveils au milieu de la nuit, ou reveil tres tot sans pouvoir vous rendormir ?",
                "ar": "هذا النوم المكسور: صعوبة النوم، استيقظ في وسط الليل، أو استيقظ مبكرًا دون قدرة على النوم؟",
            },
            [{"default": True, "next": "dur"}],
        ),
        "dur": node(
            {
                "darija": "هاد الشكل ديال الرقد داوم شحال؟ أيام، أو أكثر من شهر؟",
                "fr": "Depuis combien de temps ce sommeil dure-t-il ? Quelques jours, ou plus d'un mois ?",
                "ar": "منذ كم يدوم هذا النوم؟ أيام أم أكثر من شهر؟",
            },
            [
                {"any": ["شهر", "mois", "simana", "كيعاود", "zcuy", "پي"], "next": "jour",
                 "ack": {"darija": "هادي مدة كافية لي كتبدا تهز الجسم والراي — معاك.", "fr": "C'est assez pour epuiser le corps et l'esprit. Bien note.", "ar": "هذه مدة كافية ليبدأ الجسم والذهن بالإنهاك. مسجّل."}},
                {"default": True, "next": "jour", "ack": {"darija": "تصير، نراجعو.", "fr": "D'accord, maintenant le reste.", "ar": "حسنًا، نتابع."}},
            ],
            topic="duree",
        ),
        "jour": node(
            {
                "darija": "وقت النهار: كتفركس تعييت بالقوة، مزاجك ملولب، ولا كتصعّب تفكر (التركيز كتطيح)؟",
                "fr": "Le jour : fatigue intense, irritabilite, ou difficulte a concentrer ?",
                "ar": "أثناء النهار: تعب شديد، عصبية، أو صعوبة في التركيز؟",
            },
            [{"default": True, "next": "causes"}],
            topic="impact",
        ),
        "causes": node(
            {
                "darija": "وآخر شيء: واش عندك شي حاجة كتعرقل عليك الرقد — قهوة من بعد العشية، الهاتف فالسرير، ولا شي هم كيلب دوير فمخك؟",
                "fr": "Enfin : cafe le soir, ecran au lit, ou une preoccupation qui tourne en boucle dans votre tete ?",
                "ar": "وأخيرًا: قهوة في المساء، الهاتف في السرير، أو هم يدور في رأسك بلا توقف؟",
            },
            [{"default": True, "next": None}],
            topic="habitudes",
        ),
    },
}

# ---------------- mh_toc (F42) ----------------
trees["mh_toc"] = {
    "start": "obs",
    "nodes": {
        "obs": node(
            {
                "darija": "هاد الأفكار اللي كتعاودو: واش كيجيو الحسابات الرaskets بلا ما تدخل فيها ولا كتقدر تنحيهم — بحال ذنب غلط، ولا خوف أن شي حاجة كتخرب؟",
                "fr": "Ces pensees repetitives arrivent-elles seules, sans que vous les choisissiez (culpabilite, peur d'une catastrophe) ?",
                "ar": "هل تأتي هذه الأفكار المتكررة وحدها دون أن تختارها (خدمة مذنّة أو خوف من كارثة)؟",
            },
            [{"default": True, "next": "rituel", "ack": {"darija": "هادشي اسمو 'وسوا' — أفكار كتجبر تخليها بجوج، ماشي ديالك بحال.", "fr": "On appelle cela une obsession : une pensee qui s'impose, ce n'est pas une decision.", "ar": "هذا يسمى وسواس: فكرة تفرض نفسها، وليست اختيارًا."}}],
        ),
        "rituel": node(
            {
                "darija": "وباش تهدّئ راسك: كدير شي حاجة معينة — غسيل مواديات، حصر/تلشيد (مثلا كتحسب 3 مرات)، ولا ترتيب فشي شكل معين؟",
                "fr": "Pour vous apaiser : lavage des mains, comptages, ordre precis, autre rituel ?",
                "ar": "ولتهدّئ نفسك: غسيل اليدين، عدّ، ترتيب معين، طقس آخر؟",
            },
            [
                {"any": ["يدين", "غسيل", "نظافة", "lavage", "compter", "نومر", "حصر"], "next": "agenda"},
                {"default": True, "next": "agenda"},
            ],
            topic="rituel",
        ),
        "agenda": node(
            {
                "darija": "هاد الطقوس شحال ديال الوقت كياخد منك كل يوم؟ قل من نصف ساعة، ولا قرب ساعة وأكثر؟",
                "fr": "Combien de temps prennent ces rituels par jour ? Moins d'une demi-heure, ou une heure et plus ?",
                "ar": "كم من الوقت تستهلك هذه الطقوس يوميًا؟ أقل من نصف ساعة أم ساعة فأكثر؟",
            },
            [{"default": True, "next": "detresse"}],
        ),
        "detresse": node(
            {
                "darija": "آخر نقطة: واش كتنقل آنها التطيق بحال حاجة تهددك، ولا كتخجل شي حد يدخل بالسلالة؟ (واش شي حد عندك من الناس كيحس بالنسان أن هذا الطوق).",
                "fr": "Cela vous angoisse, vous punit, ou vous defait devant les proches (quelqu'un dans votre entourage vous fait ressortir) ?",
                "ar": "هل يقلقك هذا ويعاقبك، أو يخجلك أمام المقربين؟",
            },
            [{"default": True, "next": None}],
            topic="impact",
        ),
    },
}

# ---------------- mh_ptsd (F43.1) ----------------
trees["mh_ptsd"] = {
    "start": "event",
    "nodes": {
        "event": node(
            {
                "darija": "هنا غادي نسولك حاجة حسّاسة، وانت حر ما تجاوبش. واش وقع ليك شي حدث صعيبة (حادثة، دال/عنف، ليلة صعيبة) مازال كيرجع ليك للريسك؟",
                "fr": "Question delicate, vous pouvez ne pas y repondre. Un evenement difficile (accident, violence, nuit eprouvante) revient-il encore ?",
                "ar": "سؤال حساس، وتك ما تجاوب. هل وقع لك حدث صعب (حادث، عنف) وما زال يرد إليك؟",
            },
            [{"default": True, "next": "film"}],
        ),
        "film": node(
            {
                "darija": "كيفاش كيرجع ليك؟ لقطات بحال فيلم كتعايد تعيشو بنفسك، كوابيس فالليل، ولا ذكريات كتدخل بلا سبل؟",
                "fr": "Comment revient-il : images comme un film (revécu), cauchemars, ou souvenirs qui s'imposent sans raison ?",
                "ar": "كيف يرتد: مشاهد كفيلم، كوابيس ليلية، أم ذكريات تفرض نفسها؟",
            },
            [{"default": True, "next": "evitement"}],
            topic="flashback",
        ),
        "evitement": node(
            {
                "darija": "وما بعد: واش بديتي كتجنب الناس والأماكن اللي كفكرك بيها، ولا كتصل راسك مركز، وثقة كل شيء تسييره واظي؟",
                "fr": "Evitez-vous depuis des personnes et lieux qui vous rappellent l'evenement, ou vous tenez-vous en etat d'alerte ?",
                "ar": "هل بدأت تتجنب الأشخاص والأماكن التي تذكّرك بالحدث، أو تبقى في حالة تأهب؟",
            },
            [{"default": True, "next": "agenda"}],
            topic="evitement",
        ),
        "agenda": node(
            {
                "darija": "وآخر نقطة مهمة: هاد الشهور ديال Alert رأسك — كان كيحس بالخوف حتى فحالات آمنة، صعوبة الرقد؟",
                "fr": "Enfin : depuis cette periode, sentez-vous en alerte sans raison, vous compare aux autres ?",
                "ar": "أخيرًا: منذ هذه الفترة، تشعر بالخوف دون سبب، وصعوبة النوم؟",
            },
            [{"default": True, "next": None}],
            topic="hypervigilance",
        ),
    },
}

json.dump(d, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("arbres:", list(trees.keys()))
