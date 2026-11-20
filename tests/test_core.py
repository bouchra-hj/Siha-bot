import pytest

from app.core.detector import SymptomDetector
from app.core.language import detect_language
from app.core.normalize import detect_duration, detect_severity, normalize_text
from app.knowledge.kb import KnowledgeBase


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase()


@pytest.fixture(scope="module")
def detector(kb):
    return SymptomDetector(kb.symptoms)


def test_normalize_arabizi_digit():
    assert normalize_text("rassi kaywje3 daba") == "rassi kaywjea daba"
    assert normalize_text("Wje3 f Rassi") == "wjea f rassi"


def test_normalize_arabic_script():
    assert normalize_text("خالت تعطيه") != ""
    n = normalize_text("راسي كيوجَعني")
    assert n == "راسي كيوجعني"


def test_norm_french_accents():
    assert normalize_text("Céphalée") == "cephalee"


def test_language_detection():
    assert detect_language("راسي كيوجعني بزاف") == "darija"
    assert detect_language("Je ressens un mal de tete depuis hier") == "fr"
    assert detect_language("wje3 f rassi bzaf") == "darija"


def test_detect_darija_arabic_script(detector):
    a = detector.analyze("راسي كيوجعني بزاف", "darija")
    assert "cephalalgia" in a.symptoms
    assert a.severity == "SEVERE"


def test_detect_darija_latin(detector):
    a = detector.analyze("salam, rassi kaywje3 daba", "darija")
    assert "cephalalgia" in a.symptoms


def test_detect_french(detector):
    a = detector.analyze("J'ai mal a la tete et des vertiges", "fr")
    assert "cephalalgia" in a.symptoms
    assert "dizziness" in a.symptoms


def test_negation(detector):
    a = detector.analyze("ما كنحسش بالدوخة", "darija")
    d = [x for x in a.detections if x.symptom_id == "dizziness"]
    assert d and d[0].negated
    assert "dizziness" not in a.symptoms


def test_duration(detector):
    a = detector.analyze("راسي كيوجعني منذ 3 أيام", "darija")
    assert a.duration and a.duration["value"] == 3 and a.duration["unit"] == "day"


def test_duration_french(detector):
    a = detector.analyze("maux de tete depuis 2 semaines", "fr")
    d = detect_duration("depuis 2 semaines")
    assert a.duration and d["value"] == 2


def test_severity_states(detector):
    assert detect_severity("وجع خفيف شوية") == "MILD"
    assert detect_severity("وجع قاسح بزاف") == "SEVERE"
