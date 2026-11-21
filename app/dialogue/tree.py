"""Arborescence de questions de depistage (anamnese contextuelle).

Chaque arbre repond a un drapeau (mh_depression, mh_anxiety...) :
la question suivante depend de la reponse precedente (mots-cles),
comme une anamnese reelle : "je me sens triste" -> D'ou vient ce
sentiment ? -> depuis quand ? -> sommeil ? -> appetit ? ...
"""
from __future__ import annotations

import json
import os

from ..config import DATA_DIR
from ..core.normalize import normalize_text


# Themes secondaires captables dans N'IMPORTE QUELLE reponse.
# Le patient melange parfois plusieurs sujets en une phrase :
# "مشكل عائلي وضربت معايا وخسّرت الخدمة وما كنرقدش" -> famille + violence
# + impact professionnel + sommeil. Chaque theme recolte devient une
# question de relance mise en file, posee une par une, puis rapportee au docteur.
TOPICS: dict[str, dict] = {
    "violence": {
        "keys": ["ضرب", "ضربني", "ضربوني", "كيضرب", "يضربني", "frappe", "coups", "coup", "violence", "agression", "hits me", "he hit"],
        "q": {
            "darija": "هادي حاجة مهمة للسلامة ديالتك : واش داكشي ديال الضرب مازال كيوقع دابا، وهادي وقعت بزاف ديال المرات؟",
            "fr": "Question de securite : ces violences se produisent-elles encore aujourd'hui, et depuis combien de temps ?",
            "ar": "سؤال للسلامة: هل ما زال هذا الضرب يقع الآن، ومنذ متى؟",
        },
    },
    "culpabilite": {
        "keys": ["ذنب", "انا السبب", "بلي انا السبب", "غلطتي", "غلطتي انا", "انني مخطي", "c est ma faute", "ma faute", "culpabil"],
        "q": {
            "darija": "واش كتحس براسك غلطان، بحال أنت انت السبب فاللي وقع؟",
            "fr": "Avez-vous le sentiment d'etre fautif, comme si tout etait votre faute ?",
            "ar": "هل تشعر بالذنب، وكأنك أنت السبب فيما حدث؟",
        },
    },
    "isolement": {
        "keys": ["بوحدي", "كنقعد بوحدي", "وحدني", "وحيد", "بلا صاحب", "بلا صحاب", "ما كنهضر مع حتى واحد", "ما عندني حتى واحد", "seul", "i seul"],
        "q": {
            "darija": "واش كتحس براسك بوحدك، ما كاين حتى واحد كيهضر معاك وكتشوف معاه داك الحال؟",
            "fr": "Avez-vous le sentiment d'etre isole, sans personne avec qui parler ?",
            "ar": "هل تشعر بالوحدة، دون أي شخص تتحدث إليه عما تشعر به؟",
        },
    },
    "substance": {
        "keys": ["كحول", "لخمر", "الخمرة", "تبغ", "سيكارو", "سيجارة", "دروغ", "حشيش", "الضاك", "alcohol", "tabac", "cigarette", "drogue", "cannabis", "substance"],
        "q": {
            "darija": "واش كتستعمل شي حاجة باش تهرب من هاد الحس — كحول، تبغ، دروغ ولا حشيش؟",
            "fr": "Avez-vous recours a l'alcool, au tabac ou a une substance pour fuir ce ressenti ?",
            "ar": "هل تلجأ إلى الكحول أو التبغ أو أي مادة للهرب من هذا الشعور؟",
        },
    },
    "sommeil": {
        "keys": ["كنرق", "نرق", "الرقاد", "النوم", "نعاس", "فالفراش", "ما كنرقدش", "sommeil", "dors", "dormir", "insomo", "insomnie"],
        "q": {
            "darija": "كيفاش الرقّادة ديالك دابا: كترقد مزيان، ما كتشوفش الحفو ولا كتحوف كيقلب، ولا كترقد فوق ما يلزم؟",
            "fr": "Comment se passe votre sommeil : dormez-vous bien, reveilles la nuit, ou plus que necessaire ?",
            "ar": "كيف نومك الآن: نم جيدا، أو تستيقظ ليلا، أو تنوم أكثر من اللازم؟",
        },
    },
    "appetit": {
        "keys": ["الشهية", "شحيت", "شهيت", "ما كنماكش", "بلا ماهية", "appetit", "mange"],
        "q": {
            "darija": "وريّيني الأكل: شهيتك نقصت، ولا كتاكل بزاف من قبل؟",
            "fr": "Et l'alimentation : appétit diminué, ou manger plus qu'avant ?",
            "ar": "وعن الأكل: هل نقصت شهيتك، أو أكلت أكثر من السابق؟",
        },
    },
    "euphorie": {
        "keys": ["افكار كتجري", "اراسي كتجري", "كنحس براسي فوق", "فوق السحاب", "haut energie", "bzaf diyal lenergie", "racing", "euphor", "manie"],
        "q": {
            "darija": "واش وقع ليك شي فترة كنحس براسي فوق السحاب — أفكار كتجري فكاتك، طاقة بزاف بزاف، ما كتحتاجش تنعس؟",
            "fr": "Avez-vous deja vecu une periode d'elation : idees qui s'accelerent, energie tres elevee, peu de sommeil ?",
            "ar": "هل سبق لك أن مررت بفترة من التهيج: أفكار متسارعة، طاقة عالية جدًا، قلة نوم؟",
        },
    },
}


class DialogueTrees:
    def __init__(self, data_dir: str | None = None):
        self.path = os.path.join(data_dir or DATA_DIR, "dialogue_tree.json")
        self.trees: dict = self._load()

    def _load(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f).get("trees", {})
        except (OSError, json.JSONDecodeError):
            return {}

    def reload(self):
        self.trees = self._load()

    def has(self, flag: str) -> bool:
        return flag in self.trees

    def start(self, flag: str) -> str | None:
        return (self.trees.get(flag) or {}).get("start")

    def node(self, flag: str, node_id: str | None) -> dict | None:
        return (self.trees.get(flag) or {}).get("nodes", {}).get(node_id or "")

    def localized(self, node: dict | None, lang: str) -> str:
        if not node:
            return ""
        q = node.get("q", {})
        return q.get(lang) or q.get("darija") or q.get("fr") or q.get("ar") or ""

    def route(self, flag: str, current_node: str | None, answer: str,
              lang: str) -> tuple[str | None, str]:
        """Choisit le noeud suivant selon la reponse -> (next_id, acknowledgment)."""
        node = self.node(flag, current_node)
        if not node:
            return None, ""
        answer_n = normalize_text(answer or "")
        chosen = None
        for branch in node.get("branches", []):
            if branch.get("default"):
                continue
            keywords = [normalize_text(k) for k in branch.get("any", [])]
            if any(k in answer_n for k in keywords if k):
                chosen = branch
                break
        if chosen is None:
            for branch in node.get("branches", []):
                if branch.get("default"):
                    chosen = branch
                    break
        if not chosen:
            return None, ""
        ack_map = chosen.get("ack", {}) or {}
        ack = (ack_map.get(lang) or ack_map.get("darija")
               or ack_map.get("fr") or ack_map.get("ar") or "")
        return chosen.get("next"), ack

    def topic_of(self, flag: str, node_id: str | None) -> str | None:
        """Theme clinique portee par un noeud de l'arbre (ou None)."""
        return (self.node(flag, node_id) or {}).get("topic")

    def default_next(self, flag: str, node_id: str | None) -> str | None:
        """Suite par defaut (reponse neutre) d'un noeud — utilisee pour
        sauter les noeuds deja couverts par un theme secondaire."""
        for branch in (self.node(flag, node_id) or {}).get("branches", []):
            if branch.get("default"):
                return branch.get("next")
        return None

    def scan_topics(self, answer: str, covered: list[str]) -> list[str]:
        """Recolte les themes secondaires NON couverts dans une reponse libre.
        L'ordre suit TOPICS (violence d'abord : question de securite)."""
        answer_n = normalize_text(answer or "")
        found: list[str] = []
        for topic, spec in TOPICS.items():
            if topic in covered:
                continue
            keys = [normalize_text(k) for k in spec.get("keys", [])]
            if any(k and k in answer_n for k in keys):
                found.append(topic)
        return found

    def clean_questions(self, lang: str) -> None:
        pass

    def topic_question(self, topic: str, lang: str) -> str:
        spec = TOPICS.get(topic) or {}
        q = spec.get("q", {})
        return (q.get(lang) or q.get("darija") or q.get("fr")
                or q.get("ar") or "")
