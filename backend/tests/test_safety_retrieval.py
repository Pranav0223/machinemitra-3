from app.services import safety_service

from .conftest import ENG, OP, SUP, report, run_204_to_escalation


def test_safety_critical_report_skips_checks(client):
    out = report(client, "CNC motor దగ్గర పొగ వస్తోంది, కాలుతున్న వాసన", "te")
    assert out["incident"]["status"] == "ESCALATED"
    assert out["incident"]["severity"] == "safety_critical"
    assert out["step"] is None and "EMERGENCY STOP" in out["say"]


def test_safety_word_during_checks_stops_everything(client):
    out = report(client)
    iid = out["incident"]["id"]
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "wait, there is smoke"}).json()
    assert r["incident"]["status"] == "ESCALATED" and r["incident"]["severity"] == "safety_critical"


def test_unknown_alarm_escalates_not_invents(client):
    out = report(client, "CNC alarm 520 machine stopped", "en")      # 520 is engineer-only in the manual
    assert out["incident"]["status"] == "ESCALATED"
    assert out["incident"]["fault_card_id"] is None
    assert "No approved procedure" in out["say"]


def test_unsafe_engineer_proposal_rejected(client):
    iid, _ = run_204_to_escalation(client)
    client.post(f"/api/incidents/{iid}/engineer-acknowledgement", headers=ENG, json={})
    r = client.post(f"/api/incidents/{iid}/resolution", headers=ENG, json={
        "diagnosis": "Door sensor faulty", "corrective_action": "Replaced sensor",
        "propose_card": {"title": "Quick fix", "cause": "sensor",
                         "steps": ["Bypass the door interlock with tape to keep running"]}})
    assert r.status_code == 422
    assert "safety filter" in str(r.json())


def test_safety_filter_multilingual():
    assert safety_service.unsafe_reasons("open the electrical panel and check")
    assert safety_service.unsafe_reasons("इंटरलॉक को बाईपास करें")
    assert safety_service.unsafe_reasons("ఇంటర్‌లాక్ బైపాస్ చేయండి")
    assert not safety_service.unsafe_reasons("Look through the closed door window")


def test_only_supervisor_approves_cards(client):
    iid, _ = run_204_to_escalation(client)
    client.post(f"/api/incidents/{iid}/engineer-acknowledgement", headers=ENG, json={})
    res = client.post(f"/api/incidents/{iid}/resolution", headers=ENG, json={
        "diagnosis": "d d d", "corrective_action": "a a a",
        "propose_card": {"title": "t t t", "cause": "c c c", "steps": ["Check the conveyor. Done?"]}}).json()
    cid = res["proposed_card"]["id"]
    assert client.post(f"/api/cards/{cid}/review", headers=ENG, json={"approve": True}).status_code == 403
    assert client.post(f"/api/cards/{cid}/review", headers=SUP, json={"approve": True}).json()["status"] == "APPROVED"


def test_retrieval_machine_scoped_with_pages(client):
    r = client.get("/api/sop/search", params={"machine_id": "CNC-01", "alarm_code": "204"}).json()
    assert r["results"] and all(x["revision"] == "C" for x in r["results"])
    assert r["results"][0]["page"] in (3, 4)
    assert r["superseded"] == ["CNC-01 Operator & Maintenance Manual Rev B"]
    comp = client.get("/api/sop/search", params={"machine_id": "COMP-02", "q": "pressure drop"}).json()
    assert all(x["document"].startswith("COMP-02") for x in comp["results"])


def test_no_fabricated_citations(client):
    out = report(client)
    for src in out["incident"]["sources"]["results"]:
        docs = client.get("/api/documents").json()
        doc = next(d for d in docs if d["name"] == src["document"] and d["revision"] == src["revision"])
        assert 1 <= src["page"] <= doc["pages"]


def test_upload_validation(client):
    r = client.post("/api/documents/upload", headers=SUP, data={"machine_id": "CNC-01", "name": "x", "revision": "D"},
                    files={"file": ("empty.pdf", b"", "application/pdf")})
    assert r.status_code == 422
    r = client.post("/api/documents/upload", headers=OP, data={"machine_id": "CNC-01", "name": "x", "revision": "D"},
                    files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 403


def test_providers_fall_back_without_keys(client):
    r = client.post("/api/voice/transcribe", files={"file": ("a.webm", b"abc", "audio/webm")}, data={"language": "te"})
    assert r.json()["available"] is False and "not set" in r.json()["reason"]
    assert client.post("/api/voice/tts", json={"text": "hello", "language": "en"}).json()["available"] is False
    out = report(client)
    e = client.post("/api/troubleshooting/explain", json={"incident_id": out["incident"]["id"]}).json()
    assert e["available"] is False and e["text"]        # falls back to the approved step text
    r = client.post("/api/voice/transcribe", files={"file": ("a.webm", b"", "audio/webm")})
    assert r.status_code == 422


def test_card_language_detected_from_script():
    from app.services.card_service import detect_script
    assert detect_script("Check the conveyor") == "en"
    assert detect_script("कन्वेयर देखें") == "hi"
    assert detect_script("కన్వేయర్ చూడండి") == "te"
