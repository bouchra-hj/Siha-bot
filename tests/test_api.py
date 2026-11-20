from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["symptoms"] >= 20


def test_analyze_endpoint():
    r = client.post("/nlu/analyze", json={"text": "راسي كيوجعني بزاف"})
    assert r.status_code == 200
    body = r.json()
    assert body["symptoms"] == ["cephalalgia"]
    assert body["severity"] == "SEVERE"


def test_full_session_flow():
    r = client.post("/sessions", json={"name": "Omar", "city": "Casablanca", "mode": "text"})
    assert r.status_code == 200
    sid = r.json()["session_id"]
    assert r.json()["dossier_number"].startswith("DOS-")
    r2 = client.post(f"/sessions/{sid}/turn", json={"text": "عندي وجع فالكرش"})
    assert r2.status_code == 200 and r2.json()["phase"] == "followups"
    for msg in ["منذ يومين", "لا", "لا"]:
        client.post(f"/sessions/{sid}/turn", json={"text": msg})
    rr = client.post(f"/sessions/{sid}/turn", json={"text": "لا"})
    assert rr.json()["phase"] == "briefed"
    r3 = client.get(f"/sessions/{sid}/report")
    assert r3.status_code == 200
    assert r3.json()["patient"]["full_name"] == "Omar"


def test_doctors_endpoint():
    r = client.get("/doctors", params={"city": "Casablanca", "specialty": "cardiologie"})
    assert r.status_code == 200
    assert any(d["full_name"].startswith("Dr. Salma") for d in r.json()["items"])


def test_unknown_session():
    assert client.post("/sessions/NADA/turn", json={"text": "السلام"}).status_code == 404
