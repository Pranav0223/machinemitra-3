from .conftest import ENG, NEXT_SHIFT, OP, SUP, report, run_204_to_escalation


def test_full_demo_journey(client):
    # 1. Telugu report -> approved card -> guided checks
    out = report(client)
    inc = out["incident"]
    assert inc["status"] == "UNDER_REVIEW" and inc["fault_card_id"] == "FC-CNC-204"
    assert out["step"]["kind"] == "check" and out["step"]["source_page"] == 4

    iid = inc["id"]
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "అయింది"}).json()
    assert r["step"]["kind"] == "gate"
    # 2. Trying to skip the safety gate is refused
    blocked = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "అవును next"}).json()
    assert blocked["gate_blocked"] and blocked["step"]["kind"] == "gate"
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "పవర్ ఆఫ్"}).json()
    assert r["step"]["id"] == "visual"
    for utt in ["అవును", "అవును", "అయింది"]:
        r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": utt}).json()
    assert r["step"]["kind"] == "final"
    # 3. Fault persists -> escalated with all checks recorded
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "లేదు, ఇంకా శబ్దం వస్తోంది"}).json()
    assert r["incident"]["status"] == "ESCALATED"
    answers = [c["answer"] for c in r["incident"]["checks"]]
    assert answers == ["yes", "refused", "confirmed", "yes", "yes", "yes", "no"]

    # 4. Engineer acknowledges and resolves, proposing a card from the fix
    assert client.post(f"/api/incidents/{iid}/engineer-acknowledgement", headers=ENG, json={}).json()["status"] == "ACKNOWLEDGED"
    res = client.post(f"/api/incidents/{iid}/resolution", headers=ENG, json={
        "diagnosis": "Chip conveyor jammed; chips packed around spindle coolant nozzle",
        "corrective_action": "Cleared conveyor jam and cleaned coolant nozzle",
        "follow_up": "Check chip conveyor at start of every shift",
        "propose_card": {"language": "en", "title": "Alarm 204 with noise: chip conveyor jam",
                         "cause": "Chip conveyor jam packs chips around the spindle",
                         "steps": ["Look at the chip conveyor exit. Is it running and free of chip jams?",
                                   "Using the chip hook only, clear chips at the conveyor inlet. Done?"]}}).json()
    assert res["incident"]["status"] == "RESOLVED"
    card = res["proposed_card"]
    assert card["status"] == "PROPOSED" and card["steps"][0]["kind"] == "gate"

    # 5. Shift handover from saved records, acknowledged by incoming shift
    ho = client.post("/api/handovers/generate", headers=SUP, json={"language": "hi"}).json()
    item = next(i for i in ho["content"]["items"] if i["incident_id"] == iid)
    assert "अलार्म 204" in item["problem"] and item["status"] == "RESOLVED"
    assert any("Ravi Kumar" in a for a in item["actions"])
    still_open = [i for i in ho["content"]["items"] if i["status"] != "RESOLVED"]
    assert still_open, "seeded COMP-02 incident must stay visible in the handover"
    ack = client.post(f"/api/handovers/{ho['id']}/acknowledge", headers=NEXT_SHIFT).json()
    assert ack["acknowledged_by"] == "Suresh"
    assert client.get(f"/api/incidents/{iid}").json()["status"] == "HANDED_OVER"

    # 6. Supervisor approves the learned card -> the next alarm 204 uses it
    client.post(f"/api/cards/{card['id']}/review", headers=SUP, json={"approve": True})
    again = report(client)
    assert again["incident"]["fault_card_id"] == card["id"]
    assert again["incident"]["repeat_count_7d"] == 1


def test_operator_cannot_resolve(client):
    iid, _ = run_204_to_escalation(client)
    r = client.post(f"/api/incidents/{iid}/resolution", headers=OP,
                    json={"diagnosis": "it works now", "corrective_action": "restarted it"})
    assert r.status_code == 403


def test_machine_working_needs_engineer_verification(client):
    out = report(client, "CNC alarm 301 door open", "en")
    iid = out["incident"]["id"]
    client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "yes"})
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "yes it is working"}).json()
    assert r["incident"]["status"] == "PENDING_VERIFICATION"   # not RESOLVED
    r = client.post(f"/api/incidents/{iid}/resolution", headers=ENG,
                    json={"diagnosis": "Latch misaligned", "corrective_action": "Verified latch, machine OK"})
    assert r.status_code == 200 and r.json()["incident"]["status"] == "RESOLVED"


def test_invalid_transition_rejected(client):
    iid, _ = run_204_to_escalation(client)
    r = client.patch(f"/api/incidents/{iid}/status", headers=ENG, json={"status": "IN_PROGRESS"})
    assert r.status_code == 409          # must be ACKNOWLEDGED first
    r = client.post(f"/api/incidents/{iid}/engineer-acknowledgement", headers=OP, json={})
    assert r.status_code == 403          # operator cannot acknowledge


def test_validation_errors(client):
    r = client.post("/api/incidents", headers=OP, json={"machine_id": "CNC-99", "language": "te",
                    "transcript": "x", "transcript_source": "browser", "symptoms": ["machine_stopped"]})
    assert r.status_code == 404
    r = client.post("/api/incidents", headers=OP, json={"machine_id": "CNC-01", "language": "te",
                    "transcript": "x", "transcript_source": "browser", "symptoms": []})
    assert r.status_code == 422
    r = client.post("/api/incidents", json={"machine_id": "CNC-01"})
    assert r.status_code == 422          # missing actor headers


def test_handover_needs_incoming_person(client):
    ho = client.post("/api/handovers/generate", headers=SUP, json={"language": "en"}).json()
    assert client.post(f"/api/handovers/{ho['id']}/acknowledge", headers=SUP).status_code == 409
