"""FICTIONAL demo data for 'Bharat Precision Components (DEMO)'.

Machines, supervisor-approved fault cards derived from the sample manuals,
and a few historical incidents so the dashboard and handover have content.
None of this is real plant or customer data.
"""
import json
from datetime import datetime, timedelta, timezone

from . import config
from .database import db, now_iso
from .services import retrieval_service

PLANT = "Bharat Precision Components (DEMO)"

DEMO_USERS = [
    {"name": "Lakshmi", "role": "operator", "language": "te"},
    {"name": "Suresh", "role": "operator", "language": "hi"},
    {"name": "Ravi Kumar", "role": "engineer", "language": "en"},
    {"name": "Anita Sharma", "role": "supervisor", "language": "en"},
]

MACHINES = [
    {"id": "CNC-01", "name": "BPC-VM400 CNC Milling Machine", "type": "CNC milling", "location": "Line 1, Bay 2",
     "aliases": ["cnc", "milling", "సిఎన్‌సి", "సీఎన్సీ", "मिलिंग", "सीएनसी"]},
    {"id": "COMP-02", "name": "BPC-AC22 Screw Air Compressor", "type": "Air compressor", "location": "Utility Room 1",
     "aliases": ["compressor", "comp", "కంప్రెసర్", "కంప్రెషర్", "कंप्रेसर", "कम्प्रेसर"]},
]

POWER_GATE = {
    "en": ["power isolated", "power is isolated", "isolator off", "power off", "power is off"],
    "te": ["పవర్ ఆఫ్", "పవర్ ఆపేశాను", "ఐసోలేటర్ ఆఫ్", "పవర్ ఐసోలేట్", "కరెంట్ ఆఫ్"],
    "hi": ["पावर बंद", "बिजली बंद", "आइसोलेटर बंद", "पावर ऑफ"],
}
STOP_GATE = {
    "en": ["compressor stopped", "stopped it", "machine stopped"],
    "te": ["ఆపేశాను", "స్టాప్ చేశాను", "కంప్రెసర్ ఆపేశాను"],
    "hi": ["बंद कर दिया", "रोक दिया", "कंप्रेसर बंद"],
}


def T(en, te, hi):
    return {"en": en, "te": te, "hi": hi}


# Where on the machine each step points. Authored with the card (not inferred);
# the operator screen highlights this part on the machine drawing.
MACHINE_PARTS = {
    "CNC-01": ["control_panel", "isolator", "door", "spindle", "coolant", "chip_conveyor"],
    "COMP-02": ["control_panel", "isolator", "drain_valve", "hoses", "gauge", "grille", "exhaust_fan"],
}


def check(sid, text, page, part=None):
    return {"id": sid, "kind": "check", "text": text, "source_page": page, "part": part}


def gate(sid, text, phrases, say, page, rule, part=None):
    """A safety gate: opens only when one of `phrases` is heard (checked in code)."""
    return {"id": sid, "kind": "gate", "text": text, "gate_phrases": phrases, "say": say, "source_page": page,
            "rule": rule, "part": part}


def final(sid, text, page, part="control_panel"):
    return {"id": sid, "kind": "final", "text": text, "source_page": page, "part": part}


ISOLATE = gate("isolate",
    T("Switch the main isolator OFF. Say 'power isolated' to continue.",
      "మెయిన్ ఐసోలేటర్ ఆఫ్ చేయండి. కొనసాగడానికి 'పవర్ ఆఫ్' అని చెప్పండి.",
      "मेन आइसोलेटर बंद करें। आगे बढ़ने के लिए 'पावर बंद' बोलें।"),
    POWER_GATE, T("power isolated", "పవర్ ఆఫ్", "पावर बंद"), 4, "SR-03", part="isolator")

RESET_ONCE = check("reset",
    T("Switch the isolator ON and press RESET once only. Done?",
      "ఐసోలేటర్ ఆన్ చేసి RESET ఒక్కసారి మాత్రమే నొక్కండి. అయిందా?",
      "आइसोलेटर चालू करें और RESET सिर्फ़ एक बार दबाएँ। हो गया?"), 4, part="control_panel")

CARDS = [
    {
        "id": "FC-CNC-204", "machine_id": "CNC-01", "alarm_code": "204",
        "symptoms": ["machine_stopped", "unusual_noise"],
        "title": T("Alarm 204 - Spindle motor overload", "అలారం 204 - స్పిండిల్ మోటార్ ఓవర్‌లోడ్", "अलार्म 204 - स्पिंडल मोटर ओवरलोड"),
        "likely_cause": T("Tool jam, chip build-up or bearing wear", "టూల్ జామ్, చిప్స్ పేరుకుపోవడం లేదా బేరింగ్ అరుగుదల", "टूल जाम, चिप्स जमा होना या बेयरिंग घिसना"),
        "warning": T("Do not open any cover or electrical panel.", "ఏ కవర్ లేదా ఎలక్ట్రికల్ ప్యానెల్ తెరవకండి.", "कोई कवर या इलेक्ट्रिकल पैनल न खोलें।"),
        "steps": [
            check("feed_hold", T("Press FEED HOLD and wait until the spindle stops completely. Has it stopped?",
                                 "FEED HOLD నొక్కి, స్పిండిల్ పూర్తిగా ఆగే వరకు ఆగండి. ఆగిపోయిందా?",
                                 "FEED HOLD दबाएँ और स्पिंडल पूरी तरह रुकने तक रुकें। क्या यह रुक गया?"), 4, part="control_panel"),
            ISOLATE,
            check("visual", T("Look through the closed door window. Is the spindle area clear of broken tools and heavy chips? Do not open any cover.",
                              "మూసి ఉన్న డోర్ కిటికీ ద్వారా చూడండి. స్పిండిల్ ప్రాంతం శుభ్రంగా ఉందా (విరిగిన టూల్, చిప్స్ కుప్ప లేకుండా)? ఏ కవర్ తెరవకండి.",
                              "बंद दरवाज़े की खिड़की से देखें। क्या स्पिंडल का हिस्सा साफ़ है (टूटा टूल या चिप्स का ढेर नहीं)? कोई कवर न खोलें।"), 4, part="spindle"),
            check("coolant", T("Check the coolant sight glass on the left side. Is the level above the MIN line?",
                               "ఎడమ వైపు కూలెంట్ సైట్ గ్లాస్ చూడండి. లెవెల్ MIN లైన్ పైన ఉందా?",
                               "बाईं तरफ़ कूलेंट साइट ग्लास देखें। क्या लेवल MIN लाइन से ऊपर है?"), 4, part="coolant"),
            RESET_ONCE,
            final("run_test", T("Run the spindle at low speed. Is it running normally, with no alarm and no unusual sound?",
                                "స్పిండిల్‌ను తక్కువ వేగంతో నడపండి. అలారం, అసాధారణ శబ్దం లేకుండా సరిగ్గా నడుస్తోందా?",
                                "स्पिंडल को कम स्पीड पर चलाएँ। क्या यह बिना अलार्म और बिना असामान्य आवाज़ के ठीक चल रहा है?"), 4, part="spindle"),
        ],
        "source_doc": "CNC-01 Operator & Maintenance Manual", "source_revision": "C", "source_page": 4,
    },
    {
        "id": "FC-CNC-301", "machine_id": "CNC-01", "alarm_code": "301",
        "symptoms": ["door_open", "machine_stopped"],
        "title": T("Alarm 301 - Door interlock open", "అలారం 301 - డోర్ ఇంటర్‌లాక్ తెరిచి ఉంది", "अलार्म 301 - दरवाज़ा इंटरलॉक खुला"),
        "likely_cause": T("Door not fully closed or latch misaligned", "డోర్ పూర్తిగా మూయలేదు లేదా లాచ్ సరిగ్గా లేదు", "दरवाज़ा पूरा बंद नहीं या लैच ठीक नहीं"),
        "warning": T("Never bypass or tape the door interlock.", "డోర్ ఇంటర్‌లాక్‌ను ఎప్పుడూ బైపాస్ చేయకండి.", "दरवाज़ा इंटरलॉक को कभी बाईपास न करें।"),
        "steps": [
            check("close_door", T("Close the door fully. Is the latch engaged (you hear a click)?",
                                  "డోర్‌ను పూర్తిగా మూయండి. లాచ్ పట్టుకుందా (క్లిక్ శబ్దం వినిపించిందా)?",
                                  "दरवाज़ा पूरी तरह बंद करें। क्या लैच लग गया (क्लिक की आवाज़ आई)?"), 5, part="door"),
            final("cleared", T("With the door closed, press RESET once. Is alarm 301 cleared?",
                               "డోర్ మూసి ఉంచి RESET ఒక్కసారి నొక్కండి. అలారం 301 పోయిందా?",
                               "दरवाज़ा बंद रखकर RESET एक बार दबाएँ। क्या अलार्म 301 हट गया?"), 5),
        ],
        "source_doc": "CNC-01 Operator & Maintenance Manual", "source_revision": "C", "source_page": 5,
    },
    {
        "id": "FC-CNC-1050", "machine_id": "CNC-01", "alarm_code": "1050",
        "symptoms": ["coolant_low"],
        "title": T("Alarm 1050 - Coolant level low", "అలారం 1050 - కూలెంట్ లెవెల్ తక్కువ", "अलार्म 1050 - कूलेंट लेवल कम"),
        "likely_cause": T("Coolant tank below MIN line", "కూలెంట్ ట్యాంక్ MIN లైన్ కంటే తక్కువ", "कूलेंट टैंक MIN लाइन से नीचे"),
        "warning": T("Use only approved coolant mix CL-5.", "ఆమోదించిన కూలెంట్ CL-5 మాత్రమే వాడండి.", "सिर्फ़ मंज़ूर कूलेंट CL-5 इस्तेमाल करें।"),
        "steps": [
            {**ISOLATE, "source_page": 5},
            check("top_up", T("Top up with approved coolant mix CL-5 from the store up to the MAX line. Done?",
                              "స్టోర్ నుండి ఆమోదించిన కూలెంట్ CL-5 ను MAX లైన్ వరకు నింపండి. అయిందా?",
                              "स्टोर से मंज़ूर कूलेंट CL-5 को MAX लाइन तक भरें। हो गया?"), 5, part="coolant"),
            {**RESET_ONCE, "source_page": 5},
            final("cleared", T("Is alarm 1050 cleared?", "అలారం 1050 పోయిందా?", "क्या अलार्म 1050 हट गया?"), 5),
        ],
        "source_doc": "CNC-01 Operator & Maintenance Manual", "source_revision": "C", "source_page": 5,
    },
    {
        "id": "FC-COMP-PD", "machine_id": "COMP-02", "alarm_code": None,
        "symptoms": ["pressure_drop", "air_leak"],
        "title": T("Pressure drop below 6 bar", "ప్రెషర్ 6 బార్ కంటే తగ్గింది", "प्रेशर 6 बार से कम"),
        "likely_cause": T("Open drain valve, hose leak or excess air demand", "డ్రెయిన్ వాల్వ్ తెరిచి ఉండటం, హోస్ లీక్ లేదా ఎక్కువ గాలి వాడకం", "ड्रेन वाल्व खुला, होज़ लीक या ज़्यादा हवा की खपत"),
        "warning": T("Never touch pressurised hoses or fittings.", "ఒత్తిడి ఉన్న హోస్‌లు, ఫిట్టింగ్‌లను ఎప్పుడూ తాకకండి.", "दबाव वाले होज़ या फिटिंग को कभी न छुएँ।"),
        "steps": [
            check("drain", T("Is the auto-drain valve under the receiver tank closed?",
                             "రిసీవర్ ట్యాంక్ కింద ఆటో-డ్రెయిన్ వాల్వ్ మూసి ఉందా?",
                             "क्या रिसीवर टैंक के नीचे ऑटो-ड्रेन वाल्व बंद है?"), 4, part="drain_valve"),
            check("listen", T("Stand at least 1 metre away. Are the visible hose joints quiet, with no hissing? Do not touch pressurised lines.",
                              "కనీసం 1 మీటర్ దూరంలో నిలబడండి. కనిపించే హోస్ జాయింట్లు నిశ్శబ్దంగా ఉన్నాయా (గాలి లీక్ శబ్దం లేకుండా)? ఒత్తిడి ఉన్న పైపులను తాకకండి.",
                              "कम से कम 1 मीटर दूर खड़े रहें। क्या दिखने वाले होज़ जोड़ शांत हैं (हवा रिसने की आवाज़ के बिना)? दबाव वाली लाइनों को न छुएँ।"), 4, part="hoses"),
            final("gauge", T("Look at the line pressure gauge. Is it between 6 and 8 bar now?",
                             "లైన్ ప్రెషర్ గేజ్ చూడండి. ఇప్పుడు 6 నుండి 8 బార్ మధ్య ఉందా?",
                             "लाइन प्रेशर गेज देखें। क्या अब यह 6 से 8 बार के बीच है?"), 4, part="gauge"),
        ],
        "source_doc": "COMP-02 Operator Manual", "source_revision": "A", "source_page": 4,
    },
    {
        "id": "FC-COMP-107", "machine_id": "COMP-02", "alarm_code": "107",
        "symptoms": ["overheating"],
        "title": T("Alarm 107 - High discharge temperature", "అలారం 107 - అధిక డిశ్చార్జ్ ఉష్ణోగ్రత", "अलार्म 107 - ज़्यादा डिस्चार्ज तापमान"),
        "likely_cause": T("Blocked cooler air inlet or high room temperature", "కూలర్ ఎయిర్ ఇన్‌లెట్ మూసుకుపోవడం లేదా గది వేడి", "कूलर एयर इनलेट रुका होना या कमरे का ज़्यादा तापमान"),
        "warning": T("Do not open the compressor enclosure.", "కంప్రెసర్ ఎన్‌క్లోజర్ తెరవకండి.", "कंप्रेसर एनक्लोज़र न खोलें।"),
        "steps": [
            gate("stop", T("Press STOP. Do not open the enclosure. Say 'compressor stopped' to continue.",
                           "STOP నొక్కండి. ఎన్‌క్లోజర్ తెరవకండి. కొనసాగడానికి 'కంప్రెసర్ ఆపేశాను' అని చెప్పండి.",
                           "STOP दबाएँ। एनक्लोज़र न खोलें। आगे बढ़ने के लिए 'कंप्रेसर बंद कर दिया' बोलें।"),
                 STOP_GATE, T("compressor stopped", "కంప్రెసర్ ఆపేశాను", "कंप्रेसर बंद कर दिया"), 5, "SR-05", part="control_panel"),
            check("grille", T("Look at the cooler air inlet grille. Is it free of dust and blockage? Do not open panels.",
                              "కూలర్ ఎయిర్ ఇన్‌లెట్ గ్రిల్ చూడండి. దుమ్ము, అడ్డంకి లేకుండా శుభ్రంగా ఉందా? ప్యానెల్స్ తెరవకండి.",
                              "कूलर एयर इनलेट ग्रिल देखें। क्या यह धूल और रुकावट से साफ़ है? पैनल न खोलें।"), 5, part="grille"),
            final("cleared", T("Wait 15 minutes and restart. Is alarm 107 cleared?",
                               "15 నిమిషాలు ఆగి మళ్ళీ స్టార్ట్ చేయండి. అలారం 107 పోయిందా?",
                               "15 मिनट रुककर फिर से चालू करें। क्या अलार्म 107 हट गया?"), 5),
        ],
        "source_doc": "COMP-02 Operator Manual", "source_revision": "A", "source_page": 5,
    },
]

SAMPLE_DOCS = [
    ("CNC-01", "CNC-01 Operator & Maintenance Manual", "B", "CNC-01_manual_revB.pdf"),
    ("CNC-01", "CNC-01 Operator & Maintenance Manual", "C", "CNC-01_manual_revC.pdf"),
    ("COMP-02", "COMP-02 Operator Manual", "A", "COMP-02_manual_revA.pdf"),
]


# Plant safety rules referenced by gates (fictional).
SAFETY_RULES = {
    "SR-03": "Isolate power before any look inside the machine guard area.",
    "SR-05": "Stop the compressor before inspecting the cooler.",
}

# A draft card from an engineer's fix, waiting for supervisor approval in the demo.
DRAFT_107 = {
    "id": "FC-FIX-001", "machine_id": "COMP-02", "alarm_code": "107", "symptoms": ["overheating"],
    "title": T("Alarm 107 - cooler fins clogged behind grille", "అలారం 107 - గ్రిల్ వెనుక కూలర్ ఫిన్స్ మూసుకుపోయాయి",
               "अलार्म 107 - ग्रिल के पीछे कूलर फिन्स जाम"),
    "likely_cause": T("Oily dust on the cooler fins; the grille itself looks clean", "కూలర్ ఫిన్స్‌పై నూనె దుమ్ము; గ్రిల్ బయటకు శుభ్రంగా కనిపిస్తుంది",
                      "कूलर फिन्स पर तेल वाली धूल; ग्रिल बाहर से साफ़ दिखती है"),
    "warning": T("Do not open the compressor enclosure.", "కంప్రెసర్ ఎన్‌క్లోజర్ తెరవకండి.", "कंप्रेसर एनक्लोज़र न खोलें।"),
    "steps": None,  # filled below from the approved card's gate + new checks
}


def _ago(**kw) -> str:
    return (datetime.now(timezone.utc) - timedelta(**kw)).replace(microsecond=0).isoformat()


def _plus(ts: str, minutes: float) -> str:
    return (datetime.fromisoformat(ts) + timedelta(minutes=minutes)).isoformat()


# Seeded demo story. Each incident is written as the events that really happen
# in the app: operator checks (step id + answer) and status changes (with the
# same audit codes the live workflow writes). Times are minutes after the report.
OP, ENG, SYS = "operator", "engineer", "system"
STORY = [
    {   # 3 days ago: alarm 1050, top-up did not clear it, engineer found a stuck float switch.
        "id": "INC-0001", "machine": "CNC-01", "alarm": "1050", "symptoms": ["coolant_low"], "card": "FC-CNC-1050",
        "reporter": "Suresh", "lang": "hi", "transcript": "CNC-01 पर अलार्म 1050 आ रहा है, कूलेंट कम है", "ago": {"days": 3, "hours": 2},
        "diagnosis": "Coolant float switch stuck in the low position", "action": "Freed and cleaned the float switch, tested alarm",
        "events": [
            ("status", "UNDER_REVIEW", "Suresh", OP, "card_matched", {"card": "FC-CNC-1050"}, 0.2),
            ("check", "isolate", "confirmed", "पावर बंद", 1), ("check", "top_up", "yes", "हो गया", 5),
            ("check", "reset", "yes", "हो गया", 6), ("check", "cleared", "no", "नहीं, अलार्म अभी भी है", 7),
            ("status", "ESCALATED", "Suresh", OP, "fault_persists", {"step": "cleared"}, 7),
            ("status", "ACKNOWLEDGED", "Ravi Kumar", ENG, "acknowledged", None, 16),
            ("status", "RESOLVED", "Ravi Kumar", ENG, "resolved", None, 58),
            ("status", "HANDED_OVER", "Lakshmi", OP, "handed_over", None, 300),
        ]},
    {   # yesterday: alarm 1050 again (repeat fault), cleared by the card, engineer verified.
        "id": "INC-0002", "machine": "CNC-01", "alarm": "1050", "symptoms": ["coolant_low"], "card": "FC-CNC-1050",
        "reporter": "Lakshmi", "lang": "te", "transcript": "మళ్ళీ CNC లో alarm 1050 వచ్చింది, కూలెంట్ తక్కువ ఉంది", "ago": {"days": 1, "hours": 5},
        "diagnosis": "Slow coolant leak at the return hose clamp", "action": "Tightened the return hose clamp, topped up CL-5",
        "follow_up": "Check coolant level at the start of each shift",
        "events": [
            ("status", "UNDER_REVIEW", "Lakshmi", OP, "card_matched", {"card": "FC-CNC-1050"}, 0.2),
            ("check", "isolate", "confirmed", "పవర్ ఆఫ్", 1), ("check", "top_up", "yes", "అయింది", 4),
            ("check", "reset", "yes", "అయింది", 5), ("check", "cleared", "yes", "అవును, పోయింది", 6),
            ("status", "PENDING_VERIFICATION", "Lakshmi", OP, "machine_working", None, 6),
            ("status", "ACKNOWLEDGED", "Ravi Kumar", ENG, "acknowledged", None, 20),
            ("status", "RESOLVED", "Ravi Kumar", ENG, "resolved", None, 45),
            ("status", "HANDED_OVER", "Suresh", OP, "handed_over", None, 240),
        ]},
    {   # last shift: alarm 107, card did not fix it; engineer's fix became draft card FC-FIX-001.
        "id": "INC-0003", "machine": "COMP-02", "alarm": "107", "symptoms": ["overheating"], "card": "FC-COMP-107",
        "reporter": "Suresh", "lang": "hi", "transcript": "कंप्रेसर पर अलार्म 107 आ रहा है, बहुत गरम है", "ago": {"hours": 11},
        "diagnosis": "Cooler fins clogged with oily dust behind a clean-looking grille",
        "action": "Blew out the cooler fins from outside with low-pressure air, restarted after 15 minutes",
        "proposed": "FC-FIX-001",
        "events": [
            ("status", "UNDER_REVIEW", "Suresh", OP, "card_matched", {"card": "FC-COMP-107"}, 0.2),
            ("check", "stop", "refused", "हाँ", 0.5), ("check", "stop", "confirmed", "कंप्रेसर बंद कर दिया", 1),
            ("check", "grille", "yes", "हाँ, साफ़ है", 3), ("check", "cleared", "no", "नहीं, फिर से अलार्म 107", 20),
            ("status", "ESCALATED", "Suresh", OP, "fault_persists", {"step": "cleared"}, 20),
            ("status", "ACKNOWLEDGED", "Ravi Kumar", ENG, "acknowledged", None, 27),
            ("status", "IN_PROGRESS", "Ravi Kumar", ENG, "in_progress", None, 35),
            ("status", "RESOLVED", "Ravi Kumar", ENG, "resolved", None, 80),
            ("status", "RESOLVED", "Ravi Kumar", ENG, "card_proposed", {"card": "FC-FIX-001"}, 82),
        ]},
]
# This shift: escalated a few minutes ago, waiting for the engineer (live in the demo).
OPEN_NOW = {
    "id": "INC-0004", "machine": "COMP-02", "alarm": None, "symptoms": ["pressure_drop", "air_leak"], "card": "FC-COMP-PD",
    "reporter": "Lakshmi", "lang": "te", "transcript": "కంప్రెసర్ ప్రెషర్ తగ్గింది, పైపు దగ్గర గాలి లీక్ శబ్దం వస్తోంది", "ago": {"minutes": 18},
    "events": [
        ("status", "UNDER_REVIEW", "Lakshmi", OP, "card_matched", {"card": "FC-COMP-PD"}, 0.2),
        ("check", "drain", "yes", "అవును, మూసి ఉంది", 1),
        ("check", "listen", "no", "లేదు, గాలి లీక్ శబ్దం వస్తోంది", 2),
        ("status", "ESCALATED", "Lakshmi", OP, "check_failed", {"step": "listen"}, 2),
    ]}


def _insert_card(conn, c, status="APPROVED", origin="MANUAL", approved_by="Anita Sharma", approved_at=None,
                 origin_incident=None, proposed_by=None, created=None):
    conn.execute(
        "INSERT INTO fault_cards (id,machine_id,alarm_code,symptoms,title,likely_cause,warning,steps,source_doc,"
        "source_revision,source_page,status,origin,origin_incident_id,proposed_by,approved_by,approved_at,created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (c["id"], c["machine_id"], c["alarm_code"], json.dumps(c["symptoms"]),
         json.dumps(c["title"], ensure_ascii=False), json.dumps(c["likely_cause"], ensure_ascii=False),
         json.dumps(c["warning"], ensure_ascii=False), json.dumps(c["steps"], ensure_ascii=False),
         c.get("source_doc"), c.get("source_revision"), c.get("source_page"), status, origin, origin_incident,
         proposed_by, approved_by, approved_at, created or now_iso()))


def _insert_story(conn, sp):
    from .services.incident_service import current_shift
    from .services.language_service import detect_language
    t0 = _ago(**sp["ago"])
    card = next(c for c in CARDS if c["id"] == sp["card"])
    steps = {s["id"]: s for s in card["steps"]}
    final = [e for e in sp["events"] if e[0] == "status"][-1][1]
    step_idx = len({e[1] for e in sp["events"] if e[0] == "check" and e[2] in ("yes", "confirmed")})
    conn.execute(
        "INSERT INTO incidents (id,machine_id,reporter,shift,language,transcript,transcript_source,spoken_language,alarm_code,"
        "symptoms,severity,fault_card_id,procedure_step,status,diagnosis,corrective_action,follow_up,resolved_by,created_at,updated_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sp["id"], sp["machine"], sp["reporter"], current_shift(datetime.fromisoformat(t0)), sp["lang"], sp["transcript"],
         "browser", detect_language(sp["transcript"]), sp["alarm"], json.dumps(sp["symptoms"]), "normal", sp["card"],
         step_idx, final, sp.get("diagnosis"), sp.get("action"), sp.get("follow_up"),
         "Ravi Kumar" if sp.get("action") else None, t0, t0))
    conn.execute("INSERT INTO audit (incident_id,from_status,to_status,actor,role,note,code,meta,at) VALUES (?,?,?,?,?,?,?,?,?)",
                 (sp["id"], None, "REPORTED", sp["reporter"], OP, "Reported by voice (browser speech recognition)",
                  "reported_voice", json.dumps({"source": "browser"}), t0))
    prev = "REPORTED"
    for e in sp["events"]:
        if e[0] == "check":
            _, sid, ans, utt, mins = e
            s = steps[sid]
            conn.execute("INSERT INTO checks (incident_id,step_id,step_text,kind,answer,utterance,actor,at) VALUES (?,?,?,?,?,?,?,?)",
                         (sp["id"], sid, s["text"]["en"], s["kind"], ans, f"[voice] {utt}", sp["reporter"], _plus(t0, mins)))
        else:
            _, to, actor, role, code, meta, mins = e
            note = {"resolved": f"Resolved: {sp.get('action')}", "card_proposed": f"Proposed {sp.get('proposed')} as a new fault card"}.get(code)
            conn.execute("INSERT INTO audit (incident_id,from_status,to_status,actor,role,note,code,meta,at) VALUES (?,?,?,?,?,?,?,?,?)",
                         (sp["id"], prev, to, actor, role, note, code, json.dumps(meta) if meta else None, _plus(t0, mins)))
            prev = to
    conn.execute("UPDATE incidents SET updated_at=? WHERE id=?", (_plus(t0, sp["events"][-1][-1]), sp["id"]))


def seed(force: bool = False) -> None:
    """Load the fictional demo plant. `force` re-seeds after a wipe (demo reset)."""
    with db() as conn:
        if conn.execute("SELECT COUNT(*) FROM machines").fetchone()[0] and not force:
            return
        for m in MACHINES:
            conn.execute("INSERT INTO machines (id,name,type,location,aliases) VALUES (?,?,?,?,?)",
                         (m["id"], m["name"], m["type"], m["location"], json.dumps(m["aliases"], ensure_ascii=False)))
        for c in CARDS:
            _insert_card(conn, c, approved_at=_ago(days=30), created=_ago(days=31))
        for sp in STORY:
            _insert_story(conn, sp)
        base = next(c for c in CARDS if c["id"] == "FC-COMP-107")
        draft = {**DRAFT_107, "steps": [
            base["steps"][0],
            check("fix_1", T("Shine a torch through the grille. Are the cooler fins behind it free of oily dust? Do not open panels.",
                             "గ్రిల్ ద్వారా టార్చ్ వేసి చూడండి. వెనుక ఉన్న కూలర్ ఫిన్స్‌పై నూనె దుమ్ము లేదా? ప్యానెల్స్ తెరవకండి.",
                             "ग्रिल से टॉर्च डालकर देखें। क्या पीछे के कूलर फिन्स पर तेल वाली धूल नहीं है? पैनल न खोलें।"), None, part="grille"),
            check("fix_2", T("Is the room exhaust fan above the compressor running?",
                             "కంప్రెసర్ పైన ఉన్న రూమ్ ఎగ్జాస్ట్ ఫ్యాన్ తిరుగుతోందా?",
                             "क्या कंप्रेसर के ऊपर वाला रूम एग्ज़ॉस्ट फ़ैन चल रहा है?"), None, part="exhaust_fan"),
            final("fix_final", T("Restart after 15 minutes. Is alarm 107 cleared?", "15 నిమిషాల తర్వాత మళ్ళీ స్టార్ట్ చేయండి. అలారం 107 పోయిందా?",
                                 "15 मिनट बाद फिर चालू करें। क्या अलार्म 107 हट गया?"), None),
        ], "source_doc": "Engineer fix on INC-0003"}
        _insert_card(conn, draft, status="PROPOSED", origin="ENGINEER_FIX", approved_by=None,
                     origin_incident="INC-0003", proposed_by="Ravi Kumar", created=_ago(hours=9, minutes=40))

    for mid, name, rev, fname in SAMPLE_DOCS:
        path = config.DOCS_DIR / fname
        if path.exists():
            retrieval_service.index_document(mid, name, rev, path, is_sample=True)

    # The previous shift handed over 40 minutes ago (real generator, real records)...
    from .services import handover_service
    from .services.incident_service import PLANT_TZ, current_shift
    prev_shift = {"A": "C", "B": "A", "C": "B"}[current_shift()]
    ho = handover_service.generate("te", "Suresh", shift=prev_shift, at=_ago(minutes=40))
    handover_service.acknowledge(ho["id"], "Lakshmi", "operator", at=_ago(minutes=35))
    # ...and the current shift has one incident escalated and waiting for the engineer.
    with db() as conn:
        _insert_story(conn, OPEN_NOW)
