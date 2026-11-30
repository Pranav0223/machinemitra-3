"""Server-side spoken/displayed messages in Telugu, Hindi and English.

Technical identifiers ({machine}, {alarm}, {incident}) are inserted verbatim.
Translations were written for the demo and should be reviewed by native speakers.
"""
MESSAGES: dict[str, dict[str, str]] = {
    "card_found": {
        "en": "Approved procedure found: {title}. I will guide you step by step.",
        "te": "ఆమోదించిన విధానం దొరికింది: {title}. నేను మీకు దశలవారీగా చెబుతాను.",
        "hi": "मंज़ूर प्रक्रिया मिली: {title}. मैं आपको एक-एक कदम बताऊँगा।",
    },
    "no_card": {
        "en": "No approved procedure was found for this issue. This incident will be escalated to the maintenance engineer.",
        "te": "ఈ సమస్యకు ఆమోదించిన విధానం దొరకలేదు. ఈ సంఘటనను మెయింటెనెన్స్ ఇంజనీర్‌కు పంపుతున్నాను.",
        "hi": "इस समस्या के लिए कोई मंज़ूर प्रक्रिया नहीं मिली। यह मामला मेंटेनेंस इंजीनियर को भेजा जा रहा है।",
    },
    "safety_critical": {
        "en": "Safety alert. Press EMERGENCY STOP, move away from {machine}, and inform your supervisor. Do not attempt any checks. Maintenance has been alerted.",
        "te": "భద్రతా హెచ్చరిక. EMERGENCY STOP నొక్కండి, {machine} నుండి దూరంగా వెళ్ళండి, సూపర్‌వైజర్‌కు చెప్పండి. ఎలాంటి చెక్‌లు చేయకండి. మెయింటెనెన్స్‌కు సమాచారం ఇచ్చాను.",
        "hi": "सुरक्षा चेतावनी। EMERGENCY STOP दबाएँ, {machine} से दूर हटें और सुपरवाइज़र को बताएँ। कोई जाँच न करें। मेंटेनेंस को सूचना दे दी गई है।",
    },
    "gate_refused": {
        "en": "This is a safety step. I cannot continue until you say: \"{phrase}\".",
        "te": "ఇది భద్రతా దశ. మీరు \"{phrase}\" అని చెప్పే వరకు నేను ముందుకు వెళ్ళను.",
        "hi": "यह सुरक्षा कदम है। जब तक आप \"{phrase}\" नहीं बोलते, मैं आगे नहीं बढ़ूँगा।",
    },
    "unclear": {
        "en": "Sorry, I did not understand. Please say yes or no.",
        "te": "క్షమించండి, అర్థం కాలేదు. దయచేసి అవును లేదా లేదు అని చెప్పండి.",
        "hi": "माफ़ कीजिए, समझ नहीं आया। कृपया हाँ या नहीं बोलें।",
    },
    "check_failed": {
        "en": "Understood. I am stopping the checks and escalating {incident} to maintenance with everything you have done so far.",
        "te": "అర్థమైంది. చెక్‌లు ఆపి, మీరు చేసినవన్నీ కలిపి {incident} ను మెయింటెనెన్స్‌కు పంపుతున్నాను.",
        "hi": "समझ गया। जाँच रोककर, अब तक की सारी जानकारी के साथ {incident} मेंटेनेंस को भेज रहा हूँ।",
    },
    "fault_persists": {
        "en": "The fault is still there. {incident} has been escalated to the maintenance engineer with all checks recorded.",
        "te": "సమస్య ఇంకా ఉంది. అన్ని చెక్‌ల వివరాలతో {incident} ను మెయింటెనెన్స్ ఇంజనీర్‌కు పంపాను.",
        "hi": "समस्या अभी भी है। सभी जाँचों के रिकॉर्ड के साथ {incident} मेंटेनेंस इंजीनियर को भेज दिया गया है।",
    },
    "pending_verification": {
        "en": "Good. The machine is working. {incident} is waiting for the engineer to verify before it is closed.",
        "te": "మంచిది. మెషిన్ పనిచేస్తోంది. {incident} ను మూసే ముందు ఇంజనీర్ ధృవీకరించాలి.",
        "hi": "अच्छा। मशीन चल रही है। {incident} बंद होने से पहले इंजीनियर की पुष्टि का इंतज़ार कर रहा है।",
    },
    "escalated_manual": {
        "en": "{incident} has been escalated to maintenance.",
        "te": "{incident} ను మెయింటెనెన్స్‌కు పంపాను.",
        "hi": "{incident} मेंटेनेंस को भेज दिया गया है।",
    },
    "ask_machine": {
        "en": "Which machine is it? Please say the machine name or number.",
        "te": "ఏ మెషిన్? దయచేసి మెషిన్ పేరు లేదా నంబర్ చెప్పండి.",
        "hi": "कौन सी मशीन है? कृपया मशीन का नाम या नंबर बताएँ।",
    },
    "ask_alarm": {
        "en": "Is there an alarm number on the display? If yes, please say it.",
        "te": "డిస్‌ప్లేలో అలారం నంబర్ ఉందా? ఉంటే చెప్పండి.",
        "hi": "क्या डिस्प्ले पर कोई अलार्म नंबर है? हो तो बताइए।",
    },
    "ask_symptom": {
        "en": "What do you see or hear? For example: stopped, noise, smell, leak.",
        "te": "మీకు ఏమి కనిపిస్తోంది లేదా వినిపిస్తోంది? ఉదా: ఆగిపోయింది, శబ్దం, వాసన, లీక్.",
        "hi": "आपको क्या दिख या सुनाई दे रहा है? जैसे: रुक गई, आवाज़, गंध, लीक।",
    },
    "learned_card": {
        "en": "This procedure was learned from a past repair ({incident}) and approved by {approver}.",
        "te": "ఈ విధానం గత రిపేర్ ({incident}) నుండి నేర్చుకున్నది, {approver} ఆమోదించారు.",
        "hi": "यह प्रक्रिया पिछली मरम्मत ({incident}) से सीखी गई है और {approver} ने मंज़ूर की है।",
    },
}

STATUS_LABELS = {
    "REPORTED": {"en": "Reported", "te": "నివేదించబడింది", "hi": "दर्ज किया गया"},
    "UNDER_REVIEW": {"en": "Operator checks in progress", "te": "ఆపరేటర్ చెక్‌లు జరుగుతున్నాయి", "hi": "ऑपरेटर जाँच जारी"},
    "PENDING_VERIFICATION": {"en": "Awaiting engineer verification", "te": "ఇంజనీర్ ధృవీకరణ కోసం వేచి ఉంది", "hi": "इंजीनियर की पुष्टि बाकी"},
    "ESCALATED": {"en": "Escalated to maintenance", "te": "మెయింటెనెన్స్‌కు పంపబడింది", "hi": "मेंटेनेंस को भेजा गया"},
    "ACKNOWLEDGED": {"en": "Acknowledged by engineer", "te": "ఇంజనీర్ స్వీకరించారు", "hi": "इंजीनियर ने स्वीकार किया"},
    "IN_PROGRESS": {"en": "Repair in progress", "te": "రిపేర్ జరుగుతోంది", "hi": "मरम्मत जारी"},
    "RESOLVED": {"en": "Resolved by engineer", "te": "ఇంజనీర్ పరిష్కరించారు", "hi": "इंजीनियर ने ठीक किया"},
    "HANDED_OVER": {"en": "Handed over", "te": "హ్యాండోవర్ అయింది", "hi": "हैंडओवर हो गया"},
}

HANDOVER_TEXT = {
    "title": {"en": "SHIFT {shift} HANDOVER", "te": "షిఫ్ట్ {shift} హ్యాండోవర్", "hi": "शिफ्ट {shift} हैंडओवर"},
    "problem": {"en": "Problem", "te": "సమస్య", "hi": "समस्या"},
    "actions": {"en": "Actions completed", "te": "పూర్తయిన చర్యలు", "hi": "पूरे किए गए काम"},
    "status": {"en": "Current status", "te": "ప్రస్తుత స్థితి", "hi": "मौजूदा स्थिति"},
    "pending": {"en": "Pending action", "te": "చేయాల్సిన పని", "hi": "बाकी काम"},
    "owner": {"en": "Owner", "te": "బాధ్యులు", "hi": "ज़िम्मेदार"},
    "none_pending": {"en": "None", "te": "ఏమీ లేదు", "hi": "कुछ नहीं"},
    "reported_by": {"en": "Fault reported by {who}", "te": "{who} సమస్యను నివేదించారు", "hi": "{who} ने समस्या दर्ज की"},
    "checks_done": {"en": "{n} approved operator check(s) completed", "te": "{n} ఆమోదించిన ఆపరేటర్ చెక్‌లు పూర్తయ్యాయి", "hi": "{n} मंज़ूर ऑपरेटर जाँच पूरी हुई"},
    "ho_fault_persisted": {"en": "Fault persisted after all approved checks", "te": "అన్ని ఆమోదించిన చెక్‌ల తర్వాత కూడా సమస్య ఉంది", "hi": "सभी मंज़ूर जाँचों के बाद भी समस्या बनी रही"},
    "ho_check_failed": {"en": "Check failed: {step}", "te": "చెక్ విఫలమైంది: {step}", "hi": "जाँच विफल: {step}"},
    "engineer_fix": {"en": "Engineer {who}: {action}", "te": "ఇంజనీర్ {who}: {action}", "hi": "इंजीनियर {who}: {action}"},
    "pending_inspect": {"en": "Engineer must inspect before the next production run", "te": "తదుపరి ప్రొడక్షన్ రన్ ముందు ఇంజనీర్ తనిఖీ చేయాలి", "hi": "अगले प्रोडक्शन रन से पहले इंजीनियर जाँच करें"},
    "pending_verify": {"en": "Engineer must verify the operator's fix", "te": "ఆపరేటర్ చేసిన సరిచేతను ఇంజనీర్ ధృవీకరించాలి", "hi": "ऑपरेटर के सुधार की इंजीनियर पुष्टि करें"},
    "pending_followup": {"en": "Follow-up: {text}", "te": "తదుపరి పని: {text}", "hi": "आगे का काम: {text}"},
    "pending_checks": {"en": "Operator checks were not finished", "te": "ఆపరేటర్ చెక్‌లు పూర్తి కాలేదు", "hi": "ऑपरेटर जाँच पूरी नहीं हुई"},
    "owner_maint": {"en": "Maintenance team", "te": "మెయింటెనెన్స్ టీమ్", "hi": "मेंटेनेंस टीम"},
    "owner_operator": {"en": "Machine operator", "te": "మెషిన్ ఆపరేటర్", "hi": "मशीन ऑपरेटर"},
    "safety": {"en": "SAFETY-CRITICAL", "te": "భద్రతా ప్రమాదం", "hi": "सुरक्षा-गंभीर"},
    "alarm": {"en": "Alarm {code}", "te": "అలారం {code}", "hi": "अलार्म {code}"},
    "sec_open": {"en": "Still open - carried forward", "te": "ఇంకా తెరిచి ఉన్నవి - తదుపరి షిఫ్ట్‌కు", "hi": "अभी खुले - अगली शिफ्ट को"},
    "sec_resolved": {"en": "Resolved this shift", "te": "ఈ షిఫ్ట్‌లో పరిష్కరించినవి", "hi": "इस शिफ्ट में ठीक हुए"},
    "sec_repeats": {"en": "Repeat faults (last 7 days)", "te": "మళ్ళీ మళ్ళీ వచ్చిన సమస్యలు (7 రోజులు)", "hi": "बार-बार आई खराबी (7 दिन)"},
    "sec_cards": {"en": "Fault cards approved this shift", "te": "ఈ షిఫ్ట్‌లో ఆమోదించిన ఫాల్ట్ కార్డులు", "hi": "इस शिफ्ट में मंज़ूर फॉल्ट कार्ड"},
    "none": {"en": "None", "te": "ఏమీ లేవు", "hi": "कोई नहीं"},
    "repeat_line": {"en": "{machine}: {fault} - {n} times", "te": "{machine}: {fault} - {n} సార్లు", "hi": "{machine}: {fault} - {n} बार"},
    "card_line": {"en": "{card} {title} - approved by {who}", "te": "{card} {title} - {who} ఆమోదించారు", "hi": "{card} {title} - {who} ने मंज़ूर किया"},
    "footer": {"en": "Built from {n} saved records, no AI text.", "te": "{n} సేవ్ చేసిన రికార్డుల నుండి తయారైంది, AI రాసిన వాక్యాలు లేవు.", "hi": "{n} सहेजे गए रिकॉर्ड से बना, कोई AI टेक्स्ट नहीं।"},
    "empty": {"en": "No open or newly resolved incidents.", "te": "తెరిచి ఉన్న లేదా కొత్తగా పరిష్కరించిన సంఘటనలు లేవు.", "hi": "कोई खुला या नया हल हुआ मामला नहीं।"},
}


def msg(key: str, lang: str, **kw) -> str:
    table = MESSAGES[key] if key in MESSAGES else HANDOVER_TEXT[key]
    return (table.get(lang) or table["en"]).format(**kw)


def tr(field: dict | str | None, lang: str) -> str:
    """Pick a language from a {te,hi,en} dict, falling back to English."""
    if field is None:
        return ""
    if isinstance(field, str):
        return field
    return field.get(lang) or field.get("en") or next(iter(field.values()), "")
