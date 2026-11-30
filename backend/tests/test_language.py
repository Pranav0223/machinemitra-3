from app.services import language_service as L

MACHINES = [{"id": "CNC-01", "aliases": ["cnc", "milling"]}, {"id": "COMP-02", "aliases": ["compressor", "కంప్రెసర్", "कंप्रेसर"]}]


def test_telugu_code_mixed():
    t = "ఈ CNC machine ఆగిపోయింది. Display లో alarm 204 వస్తోంది. Motor దగ్గర unusual sound కూడా ఉంది."
    assert L.extract_alarm_code(t) == "204"
    assert set(L.extract_symptoms(t)) == {"machine_stopped", "unusual_noise"}
    assert L.detect_machine(t, MACHINES) == "CNC-01"


def test_hindi():
    t = "कंप्रेसर का प्रेशर कम हो गया है और लीक की आवाज़ आ रही है"
    assert L.detect_machine(t, MACHINES) == "COMP-02"
    assert {"pressure_drop", "air_leak", "unusual_noise"} <= set(L.extract_symptoms(t))
    assert L.extract_alarm_code(t) is None


def test_english_and_spoken_digits():
    assert L.extract_alarm_code("machine stopped with alarm two zero four") == "204"
    assert L.extract_alarm_code("alarm 2 0 4 on display") == "204"
    assert L.extract_alarm_code("అలారం ౨౦౪") == "204"          # Telugu digits preserved as code
    assert L.extract_alarm_code("error code 1050") == "1050"


def test_machine_id_not_translated():
    assert L.detect_machine("comp-02 pressure low", MACHINES) == "COMP-02"


def test_answers_negative_wins():
    assert L.parse_answer("yes done") == "yes"
    assert L.parse_answer("not done") == "no"
    assert L.parse_answer("అవును") == "yes"
    assert L.parse_answer("లేదు, ఇంకా శబ్దం వస్తోంది") == "no"
    assert L.parse_answer("हाँ हो गया") == "yes"
    assert L.parse_answer("नहीं हुआ") == "no"
    assert L.parse_answer("hmm") is None


def test_gate_needs_specific_phrase():
    gate = {"en": ["power isolated"], "te": ["పవర్ ఆఫ్"], "hi": ["पावर बंद"]}
    assert L.matches_gate("power isolated", gate)
    assert L.matches_gate("సరే పవర్ ఆఫ్ చేశాను", gate)
    assert not L.matches_gate("yes", gate)
    assert not L.matches_gate("next", gate)
    assert not L.matches_gate("power isolated? no not yet", gate)


def test_safety_critical_symptoms():
    assert "smoke" in L.extract_symptoms("motor nundi పొగ వస్తోంది")
    assert "burning_smell" in L.extract_symptoms("जलने की बदबू आ रही है")
