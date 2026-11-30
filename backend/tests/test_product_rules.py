"""Rules the product promises, checked through the API (not only hidden in the UI)."""
from .conftest import ENG, OP, SUP, report, run_204_to_escalation


def _report_text(client, text, lang, machine):
    return client.post("/api/incidents", headers=OP, json={
        "machine_id": machine, "language": lang, "transcript": text, "transcript_source": "browser",
        "alarm_code": None, "symptoms": ["machine_stopped"]})


def test_role_based_access_to_resolve_and_approve(client):
    iid, _ = run_204_to_escalation(client)
    body = {"diagnosis": "Chip jam at nozzle", "corrective_action": "Cleared jam"}
    assert client.post(f"/api/incidents/{iid}/resolution", headers=SUP, json=body).status_code == 403
    assert client.post(f"/api/incidents/{iid}/resolution", headers=OP, json=body).status_code == 403
    # the seeded draft card can only be approved by a supervisor
    assert client.post("/api/cards/FC-FIX-001/review", headers=OP, json={"approve": True}).status_code == 403
    assert client.post("/api/cards/FC-FIX-001/review", headers=ENG, json={"approve": True}).status_code == 403
    # rejecting needs a reason
    assert client.post("/api/cards/FC-FIX-001/review", headers=SUP, json={"approve": False}).status_code == 422
    # only an operator answers guided steps; only an operator reports
    assert client.post(f"/api/incidents/{iid}/answer", headers=ENG, json={"utterance": "yes"}).status_code == 403


def test_danger_word_in_hindi_and_telugu_skips_all_checks(client):
    r = _report_text(client, "CNC-01 अलार्म 204, मोटर से धुआं निकल रहा है", "hi", "CNC-01").json()
    assert r["incident"]["status"] == "ESCALATED" and r["step"] is None
    assert r["incident"]["severity"] == "safety_critical" and "धुआं" in r["danger"]
    r = _report_text(client, "కంప్రెసర్ దగ్గర మంట వస్తోంది", "te", "COMP-02").json()
    assert r["incident"]["status"] == "ESCALATED" and "మంట" in r["danger"]
    hist = r["incident"]["history"]
    assert hist[-1]["code"] == "danger" and hist[-1]["meta"]["words"] == ["మంట"]
    # Hindi "आगे" (ahead) must not be read as "आग" (fire)
    from app.services.language_service import danger_words
    assert danger_words("आगे बढ़िए") == [] and danger_words("आग लगी है")


def test_danger_word_during_steps_in_telugu(client):
    iid = report(client)["incident"]["id"]
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "మోటార్ నుండి పొగ వస్తోంది"}).json()
    assert r["incident"]["status"] == "ESCALATED" and r["danger"] == ["పొగ"]
    assert r["incident"]["checks"][-1]["answer"] == "safety_stop"


def test_gate_cannot_be_skipped_via_api(client):
    iid = report(client)["incident"]["id"]
    client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "అయింది"})
    for utt in ["yes", "next", "ok done", "అవును", "हाँ", "power not isolated"]:
        r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": utt, "via": "button"}).json()
        assert r["gate_blocked"] and r["step"]["kind"] == "gate" and r["step"]["rule"] == "SR-03"
    # status cannot be forced past the procedure either
    assert client.patch(f"/api/incidents/{iid}/status", headers=OP, json={"status": "PENDING_VERIFICATION"}).status_code == 422
    assert client.get(f"/api/incidents/{iid}").json()["procedure_step"] == 1
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "power isolated"}).json()
    assert r["step"]["id"] == "visual"


def test_repeat_is_not_recorded_as_an_answer(client):
    iid = report(client)["incident"]["id"]
    r = client.post(f"/api/incidents/{iid}/answer", headers=OP, json={"utterance": "మళ్ళీ చెప్పండి"}).json()
    assert r["repeat"] and r["step"]["index"] == 0 and r["incident"]["checks"] == []


def test_draft_card_not_used_until_approved_then_used(client):
    text = "COMP-02 alarm 107, compressor is too hot"
    u = client.post("/api/understand", json={"text": text, "language": "en", "machine_id": "COMP-02"}).json()
    assert u["matched_card"]["id"] == "FC-COMP-107"          # FC-FIX-001 is still PROPOSED
    first = report(client, text, "en", "COMP-02")
    assert first["incident"]["fault_card_id"] == "FC-COMP-107"
    card = client.get("/api/cards/FC-FIX-001").json()
    assert card["status"] == "PROPOSED" and card["related_card"]["id"] == "FC-COMP-107"
    ok = client.post("/api/cards/FC-FIX-001/review", headers=SUP, json={"approve": True, "note": "Checked on floor"}).json()
    assert ok["status"] == "APPROVED" and ok["approved_at"] and ok["review_note"] == "Checked on floor"
    again = report(client, text, "en", "COMP-02")
    assert again["incident"]["fault_card_id"] == "FC-FIX-001"
    assert again["card"]["origin_incident_id"] == "INC-0003" and again["card"]["approved_by"] == "Anita Sharma"
    # the approval shows on the incident the card was learned from
    codes = [h["code"] for h in client.get("/api/incidents/INC-0003").json()["history"]]
    assert "card_proposed" in codes and "card_approved" in codes
    assert client.get("/api/dashboard/summary").json()["learned_cards"] == 1


def test_seeded_demo_tells_the_story_and_reset_replays_it(client):
    s = client.get("/api/dashboard/summary").json()
    assert s["escalated"] == 1 and s["proposed_cards"] == 1 and s["median_ack_minutes"] is not None
    assert any(r["fault"] == "1050" and r["count"] == 2 for r in s["repeated_faults"])
    hos = client.get("/api/handovers").json()
    assert hos and hos[0]["acknowledged_by"] == "Lakshmi"
    report(client)
    assert len(client.get("/api/incidents").json()) == 5
    assert client.post("/api/demo/reset").json()["ok"]
    incs = client.get("/api/incidents").json()
    assert sorted(i["id"] for i in incs) == ["INC-0001", "INC-0002", "INC-0003", "INC-0004"]
    assert client.get("/api/cards/FC-FIX-001").json()["status"] == "PROPOSED"


def test_handover_sections(client):
    iid, _ = run_204_to_escalation(client)
    client.post(f"/api/incidents/{iid}/engineer-acknowledgement", headers=ENG, json={})
    client.post(f"/api/incidents/{iid}/resolution", headers=ENG, json={"diagnosis": "Chip jam", "corrective_action": "Cleared"})
    client.post("/api/cards/FC-FIX-001/review", headers=SUP, json={"approve": True})
    ho = client.post("/api/handovers/generate", headers=SUP, json={"language": "te"}).json()["content"]
    sec = ho["sections"]
    assert iid in sec["resolved"] and "INC-0004" in sec["open"]
    assert [c["card_id"] for c in sec["cards"]] == ["FC-FIX-001"]
    assert ho["record_count"] > 0 and "AI" in ho["footer"]


def test_steps_point_at_a_machine_part_and_proposals_keep_them(client):
    # Seeded card: the first CNC-204 step points at the control panel, the gate at the isolator.
    out = report(client)
    assert out["step"]["part"] == "control_panel"
    assert [p["part"] for p in out["card"]["plan"]][:2] == ["control_panel", "isolator"]
    iid, _ = run_204_to_escalation(client)
    client.post(f"/api/incidents/{iid}/engineer-acknowledgement", headers=ENG, json={})
    body = {"diagnosis": "Chip jam", "corrective_action": "Cleared", "propose_card": {
        "title": "Alarm 204 - chip jam", "cause": "Chip jam", "steps": ["Is the conveyor free?"], "parts": ["spindle_motor"]}}
    # An unknown part is refused; a known one is stored on the draft step.
    assert client.post(f"/api/incidents/{iid}/resolution", headers=ENG, json=body).status_code == 422
    body["propose_card"]["parts"] = ["chip_conveyor"]
    card = client.post(f"/api/incidents/{iid}/resolution", headers=ENG, json=body).json()["proposed_card"]
    assert [s.get("part") for s in card["steps"]] == ["isolator", "chip_conveyor", "control_panel"]
