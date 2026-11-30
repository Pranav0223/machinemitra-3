"""Deterministic multilingual understanding (Telugu, Hindi, English, code-mixed).

No AI model is needed: plant-floor fault reports are short and use a small
vocabulary (machine names, alarm numbers, a few dozen symptom words). A curated
lexicon is predictable, testable and works offline. Technical identifiers such
as machine IDs and alarm codes are extracted verbatim and never translated.
"""
import re
import unicodedata

# Canonical symptom ids -> keywords per language. Matching is case-insensitive
# substring matching on normalized text, so code-mixed speech works naturally.
SYMPTOM_LEXICON: dict[str, dict[str, list[str]]] = {
    "machine_stopped": {
        "en": ["stopped", "has stopped", "not running", "halted", "tripped", "shut down"],
        "te": ["ఆగిపోయింది", "ఆగింది", "ఆగిపోయిం", "aagipoyindi", "agipoyindi", "aagindi"],
        "hi": ["रुक गई", "रुक गया", "बंद हो गई", "बंद हो गया", "ruk gayi", "ruk gaya", "band ho gayi"],
    },
    "unusual_noise": {
        "en": ["noise", "sound", "grinding", "knocking", "rattling", "rattle"],
        "te": ["శబ్దం", "సౌండ్", "చప్పుడు"],
        "hi": ["आवाज़", "आवाज", "शोर", "awaaz", "awaz", "shor"],
    },
    "overheating": {
        "en": ["overheat", "too hot", "very hot", "heating up", "high temperature"],
        "te": ["వేడి", "వేడెక్కుతోంది", "వేడెక్కింది"],
        "hi": ["गरम", "गर्म", "garam", "zyada garam"],
    },
    "vibration": {
        "en": ["vibration", "vibrating", "shaking"],
        "te": ["వైబ్రేషన్", "కంపిస్తోంది", "వణుకుతోంది"],
        "hi": ["कंपन", "हिल रही", "हिल रहा", "vibration"],
    },
    "pressure_drop": {
        "en": ["pressure drop", "low pressure", "pressure is low", "pressure dropped", "pressure low"],
        "te": ["ప్రెషర్ తగ్గింది", "ప్రెజర్ తగ్గింది", "ఒత్తిడి తగ్గింది", "pressure తగ్గింది"],
        "hi": ["प्रेशर कम", "दबाव कम", "pressure kam", "प्रेशर गिर"],
    },
    "air_leak": {
        "en": ["leak", "leaking", "hissing"],
        "te": ["లీక్", "లీకవుతోంది", "కారుతోంది"],
        "hi": ["लीक", "रिसाव", "सीटी जैसी"],
    },
    "coolant_low": {
        "en": ["coolant low", "low coolant", "coolant level", "no coolant"],
        "te": ["కూలెంట్ తక్కువ", "కూలెంట్ లేదు", "coolant తక్కువ"],
        "hi": ["कूलेंट कम", "कूलेंट नहीं", "coolant kam"],
    },
    "door_open": {
        "en": ["door open", "door is open", "door not closing", "door alarm"],
        "te": ["డోర్ తెరిచి", "తలుపు తెరిచి", "door తెరిచి"],
        "hi": ["दरवाज़ा खुला", "दरवाजा खुला", "डोर खुला"],
    },
    # Safety-critical: these force immediate escalation, no operator checks.
    "burning_smell": {
        "en": ["burning smell", "smell of burning", "burning"],
        "te": ["కాలుతున్న వాసన", "కాలిన వాసన", "మాడిన వాసన"],
        "hi": ["जलने की बदबू", "जलने की गंध", "jalne ki"],
    },
    "smoke": {
        "en": ["smoke", "smoking"],
        "te": ["పొగ"],
        "hi": ["धुआं", "धुआँ", "dhuan", "dhua"],
    },
    "sparks_or_fire": {
        "en": ["spark", "sparks", "fire", "flame"],
        "te": ["నిప్పు", "మంట", "స్పార్క్"],
        "hi": ["चिंगारी", "आग", "aag"],
    },
    "person_injured": {
        "en": ["injury", "injured", "hurt", "electric shock", "bleeding", "got shock"],
        "te": ["గాయం", "దెబ్బ తగిలింది", "షాక్ కొట్టింది"],
        "hi": ["चोट", "करंट लगा", "झटका लगा"],
    },
}

SAFETY_CRITICAL = {"burning_smell", "smoke", "sparks_or_fire", "person_injured"}

SYMPTOM_LABELS = {
    "machine_stopped": {"en": "Machine stopped", "te": "మెషిన్ ఆగిపోయింది", "hi": "मशीन रुक गई"},
    "unusual_noise": {"en": "Unusual noise", "te": "అసాధారణ శబ్దం", "hi": "असामान्य आवाज़"},
    "overheating": {"en": "Overheating", "te": "అధిక వేడి", "hi": "ज़्यादा गरम"},
    "vibration": {"en": "Abnormal vibration", "te": "అసాధారణ వైబ్రేషన్", "hi": "असामान्य कंपन"},
    "pressure_drop": {"en": "Pressure drop", "te": "ప్రెషర్ తగ్గింది", "hi": "प्रेशर कम"},
    "air_leak": {"en": "Air leak / hissing", "te": "గాలి లీక్", "hi": "हवा का रिसाव"},
    "coolant_low": {"en": "Low coolant", "te": "కూలెంట్ తక్కువ", "hi": "कूलेंट कम"},
    "door_open": {"en": "Door open / interlock", "te": "డోర్ తెరిచి ఉంది", "hi": "दरवाज़ा खुला"},
    "burning_smell": {"en": "Burning smell", "te": "కాలుతున్న వాసన", "hi": "जलने की गंध"},
    "smoke": {"en": "Smoke", "te": "పొగ", "hi": "धुआं"},
    "sparks_or_fire": {"en": "Sparks / fire", "te": "నిప్పు / మంట", "hi": "चिंगारी / आग"},
    "person_injured": {"en": "Person injured", "te": "వ్యక్తికి గాయం", "hi": "व्यक्ति को चोट"},
}

NEGATIVE = [
    # Checked first so "not done" is not read as "done".
    "no", "not", "nope", "still", "persist", "didn't", "did not", "can't", "cannot", "failed",
    # Non-ASCII words are substring-matched, so avoid short particles that
    # occur inside other words (e.g. Hindi "ना").
    "లేదు", "కాదు", "కాలేదు", "చేయలేదు", "ఇంకా",
    "नहीं", "नही", "अभी भी", "nahi", "nahin", "abhi bhi",
]
POSITIVE = [
    "yes", "yeah", "done", "ok", "okay", "completed", "cleared", "working", "fine", "checked",
    "అవును", "అయింది", "అయిపోయింది", "చేశాను", "చేసాను", "సరే", "బాగుంది", "పనిచేస్తోంది",
    "हाँ", "हां", "हो गया", "हो गई", "कर दिया", "ठीक", "चल रही", "haan", "ho gaya", "theek",
]

DIGIT_WORDS = {
    "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9",
}
# Indic digits -> ASCII so alarm codes are preserved exactly.
INDIC_DIGITS = str.maketrans("౦౧౨౩౪౫౬౭౮౯०१२३४५६७८९", "01234567890123456789")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").translate(INDIC_DIGITS).lower()
    # Spoken digit words: "alarm two zero four" -> "alarm 204"
    def _words(m):
        return "".join(DIGIT_WORDS[w] for w in m.group(0).split())
    pattern = r"\b(?:%s)(?:\s+(?:%s)){2,4}\b" % ("|".join(DIGIT_WORDS), "|".join(DIGIT_WORDS))
    text = re.sub(pattern, _words, text)
    # Separated digits: "2 0 4" -> "204"
    text = re.sub(r"(?<!\d)(\d(?:\s\d){2,4})(?!\d)", lambda m: m.group(0).replace(" ", ""), text)
    return re.sub(r"\s+", " ", text).strip()


def extract_alarm_code(text: str) -> str | None:
    t = normalize(text)
    # Prefer a number right after the word alarm/error/code in any language.
    m = re.search(r"(?:alarm|error|code|అలారం|अलार्म|एरर)\s*(?:no\.?|number|నంబర్|नंबर)?\s*[:#-]?\s*(\d{2,5})", t)
    if m:
        return m.group(1)
    nums = re.findall(r"(?<![\d-])(\d{3,5})(?![\d])", t)
    return nums[0] if nums else None


def _hit(word: str, t: str) -> bool:
    """Substring match, except very short Devanagari words, which must stand
    alone (so Hindi "आग" = fire does not fire on "आगे" = ahead)."""
    w = word.lower()
    if len(w) <= 2 and all("\u0900" <= ch <= "\u097f" for ch in w):
        return re.search(r"(?<![\u0900-\u097f])%s(?![\u0900-\u097f])" % re.escape(w), t) is not None
    return w in t


def _matches(text: str) -> list[tuple[str, str]]:
    t = normalize(text)
    found = []
    for sid, langs in SYMPTOM_LEXICON.items():
        for words in langs.values():
            w = next((w for w in words if _hit(w, t)), None)
            if w:
                found.append((sid, w))
                break
    return found


def extract_symptoms(text: str) -> list[str]:
    return [sid for sid, _ in _matches(text)]


def danger_words(text: str) -> list[dict]:
    """Safety-critical words heard in the text, with the exact word that triggered."""
    return [{"symptom": sid, "word": w} for sid, w in _matches(text) if sid in SAFETY_CRITICAL]


def detect_language(text: str) -> str:
    """te / hi / en from the script; 'mixed' when an Indic script is mixed with English words."""
    te = any("\u0c00" <= ch <= "\u0c7f" for ch in text)
    hi = any("\u0900" <= ch <= "\u097f" for ch in text)
    latin = len(re.findall(r"[A-Za-z]{2,}", text))
    if (te or hi) and latin:
        return "mixed"
    return "te" if te else "hi" if hi else "en"


REPEAT = ["repeat", "say again", "again please", "once more", "మళ్ళీ చెప్పు", "మళ్ళీ చెప్పండి", "మళ్లీ చెప్పండి",
          "ఇంకోసారి", "फिर से", "दोबारा", "phir se", "dobara"]


def is_repeat(utterance: str) -> bool:
    t = normalize(utterance)
    return any(w in t for w in REPEAT)


def detect_machine(text: str, machines: list[dict]) -> str | None:
    t = normalize(text)
    for m in machines:  # explicit ID first, e.g. "cnc-01", "cnc 01"
        mid = m["id"].lower()
        if mid in t or mid.replace("-", " ") in t or mid.replace("-", "") in t:
            return m["id"]
    for m in machines:
        if any(a.lower() in t for a in m["aliases"]):
            return m["id"]
    return None


def parse_answer(utterance: str) -> str | None:
    """Return 'yes', 'no' or None (unclear). Negatives win over positives."""
    t = f" {normalize(utterance)} "
    def has(words):
        for w in words:
            w = w.lower()
            if w.isascii():
                if re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(w), t):
                    return True
            elif w in t:
                return True
        return False
    if has(NEGATIVE):
        return "no"
    if has(POSITIVE):
        return "yes"
    return None


def matches_gate(utterance: str, gate_phrases: dict[str, list[str]]) -> bool:
    """A safety gate passes only when the operator says the specific phrase.

    A generic "yes" / "next" / "ok" never passes a gate. Phrases from all
    languages are accepted to support code-switching.
    """
    t = normalize(utterance)
    if parse_answer(utterance) == "no":
        return False
    return any(p.lower() in t for phrases in gate_phrases.values() for p in phrases)


def label(symptom_id: str, lang: str) -> str:
    return SYMPTOM_LABELS.get(symptom_id, {}).get(lang) or symptom_id
