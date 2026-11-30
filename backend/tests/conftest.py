import pytest
from fastapi.testclient import TestClient

from app import config


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "SARVAM_API_KEY", "")
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    from app.main import app
    with TestClient(app) as c:
        yield c


def H(name="Lakshmi", role="operator"):
    return {"X-Actor-Name": name, "X-Actor-Role": role}


OP = H("Lakshmi", "operator")
ENG = H("Ravi Kumar", "engineer")
SUP = H("Anita Sharma", "supervisor")
NEXT_SHIFT = H("Suresh", "operator")

TE_204 = "ఈ CNC machine ఆగిపోయింది. Display లో alarm 204 వస్తోంది. Motor దగ్గర unusual sound కూడా ఉంది."


def report(client, text=TE_204, lang="te", machine="CNC-01"):
    u = client.post("/api/understand", json={"text": text, "language": lang, "machine_id": machine}).json()
    r = client.post("/api/incidents", headers=OP, json={
        "machine_id": u["machine_id"], "language": lang, "transcript": text, "transcript_source": "browser",
        "alarm_code": u["alarm_code"], "symptoms": u["symptoms"]})
    assert r.status_code == 201, r.text
    return r.json()


def run_204_to_escalation(client):
    out = report(client)
    iid = out["incident"]["id"]
    for utt in ["అయింది", "పవర్ ఆఫ్", "అవును", "అవును", "అయింది", "లేదు, ఇంకా శబ్దం వస్తోంది"]:
        res = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": utt}).json()
    return iid, res
