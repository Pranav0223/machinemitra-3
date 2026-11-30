"""Fix-to-card loop: an engineer's fix becomes a PROPOSED card; only a
supervisor can approve it. Unsafe text is rejected before anyone sees it.
"""
import json

from fastapi import HTTPException

from ..database import db, now_iso, row_to_dict, rows
from . import safety_service
from .messages import tr
from ..seed import ISOLATE as POWER_GATE_STEP, MACHINE_PARTS

LANGS = ("te", "hi", "en")
DEFAULT_WARNING = {"en": "Do not open any cover or electrical panel.",
                   "te": "ఏ కవర్ లేదా ఎలక్ట్రికల్ ప్యానెల్ తెరవకండి.",
                   "hi": "कोई कवर या इलेक्ट्रिकल पैनल न खोलें।"}


def detect_script(text: str, default: str = "en") -> str:
    """Language of a piece of text from its script (Telugu / Devanagari / Latin)."""
    if any("\u0c00" <= ch <= "\u0c7f" for ch in text):
        return "te"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    return "en" if any(ch.isascii() and ch.isalpha() for ch in text) else default


def _ml(text_by_lang: dict | str, src_lang: str) -> dict:
    """Store text per language; missing languages fall back to the source text
    and are flagged so the supervisor knows a translation is still pending.
    The source language is detected from the script, not the UI language."""
    if isinstance(text_by_lang, str):
        src_lang = detect_script(text_by_lang, src_lang)
        text_by_lang = {src_lang: text_by_lang}
    out = {k: v.strip() for k, v in text_by_lang.items() if v and v.strip()}
    src = out.get(src_lang) or next(iter(out.values()), "")
    for lang in LANGS:
        out.setdefault(lang, src)
    out["_pending"] = [l for l in LANGS if l not in text_by_lang or not text_by_lang.get(l)]
    return out


def validate_proposal(incident: dict, proposal: dict) -> list[str]:
    """Refuse a bad proposal before anything is saved. Returns the cleaned step texts."""
    steps_text = [s for s in proposal.get("steps", []) if s and s.strip()]
    if not steps_text:
        raise HTTPException(422, "A proposed card needs at least one operator step")
    problems = safety_service.check_steps(steps_text + [proposal.get("title", ""), proposal.get("cause", "")])
    if problems:
        raise HTTPException(422, {"message": "Proposal rejected by safety filter", "problems": problems})
    known = MACHINE_PARTS.get(incident["machine_id"], [])
    for part in proposal.get("parts") or []:
        if part is not None and part not in known:
            raise HTTPException(422, f"Unknown machine part '{part}' for {incident['machine_id']}")
    return steps_text


def propose_from_fix(incident: dict, proposal: dict, engineer: str) -> dict:
    lang = proposal.get("language", "en")
    steps_text = validate_proposal(incident, proposal)

    steps = []
    if proposal.get("include_power_gate", True):
        steps.append(POWER_GATE_STEP)
    raw_parts = proposal.get("parts") or []
    for i, s in enumerate(steps_text, 1):
        part = raw_parts[i - 1] if i - 1 < len(raw_parts) else None
        steps.append({"id": f"fix_{i}", "kind": "check", "text": _ml(s, lang), "source_page": None, "part": part})
    alarm = incident.get("alarm_code")
    final_q = {
        "en": f"Is the fault cleared{f' and alarm {alarm} gone' if alarm else ''}?",
        "te": f"సమస్య పోయిందా{f', అలారం {alarm} రావడం లేదా' if alarm else ''}?",
        "hi": f"क्या समस्या ठीक हो गई{f' और अलार्म {alarm} हट गया' if alarm else ''}?",
    }
    steps.append({"id": "fix_final", "kind": "final", "text": final_q, "source_page": None, "part": "control_panel"})

    with db() as conn:
        n = conn.execute("SELECT COUNT(*) FROM fault_cards WHERE origin='ENGINEER_FIX'").fetchone()[0] + 1
        cid = f"FC-FIX-{n:03d}"
        conn.execute(
            "INSERT INTO fault_cards (id,machine_id,alarm_code,symptoms,title,likely_cause,warning,steps,source_doc,"
            "source_revision,source_page,status,origin,origin_incident_id,proposed_by,created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, incident["machine_id"], alarm, json.dumps(incident["symptoms"]),
             json.dumps(_ml(proposal.get("title") or f"Fix from {incident['id']}", lang), ensure_ascii=False),
             json.dumps(_ml(proposal.get("cause", ""), lang), ensure_ascii=False),
             json.dumps(_ml(proposal["warning"], lang) if proposal.get("warning") else DEFAULT_WARNING, ensure_ascii=False),
             json.dumps(steps, ensure_ascii=False),
             f"Engineer fix on {incident['id']}", None, None, "PROPOSED", "ENGINEER_FIX",
             incident["id"], engineer, now_iso()))
    return get_card(cid)


def get_card(cid: str) -> dict:
    with db() as conn:
        c = row_to_dict(conn.execute("SELECT * FROM fault_cards WHERE id=?", (cid,)).fetchone())
    if not c:
        raise HTTPException(404, f"Unknown card '{cid}'")
    return c


def list_cards(status: str | None = None, machine_id: str | None = None) -> list[dict]:
    q, args = "SELECT * FROM fault_cards WHERE 1=1", []
    if status:
        q += " AND status=?"
        args.append(status)
    if machine_id:
        q += " AND machine_id=?"
        args.append(machine_id)
    with db() as conn:
        out = rows(conn.execute(q + " ORDER BY created_at DESC, id", args))
    return [with_related(c) for c in out]


def related_card(card: dict) -> dict | None:
    """The approved card this proposal would compete with (same machine and alarm,
    or overlapping symptoms), so the supervisor can see what changes."""
    with db() as conn:
        cands = rows(conn.execute("SELECT * FROM fault_cards WHERE machine_id=? AND status='APPROVED' AND id<>?",
                                  (card["machine_id"], card["id"])))
    same_alarm = [c for c in cands if card["alarm_code"] and c["alarm_code"] == card["alarm_code"]]
    if same_alarm:
        return sorted(same_alarm, key=lambda c: c["origin"] == "ENGINEER_FIX")[0]
    sym = [c for c in cands if set(c["symptoms"]) & set(card["symptoms"])]
    return sym[0] if sym else None


def with_related(card: dict) -> dict:
    if card["status"] == "PROPOSED":
        card["related_card"] = related_card(card)
    return card


def review(cid: str, approve: bool, actor: str, role: str, translations: dict | None = None,
           note: str | None = None) -> dict:
    if role != "supervisor":
        raise HTTPException(403, "Only a supervisor can approve or reject fault cards")
    card = get_card(cid)
    if card["status"] != "PROPOSED":
        raise HTTPException(409, f"Card {cid} is {card['status']}, not PROPOSED")
    steps = card["steps"]
    if approve and translations:
        # translations: {"step_id": {"te": "...", ...}, "title": {...}}
        all_text = []
        for s in steps:
            t = translations.get(s["id"])
            if t:
                s["text"].update({k: v for k, v in t.items() if v})
                s["text"]["_pending"] = [l for l in s["text"].get("_pending", []) if not t.get(l)]
            all_text += [v for k, v in s["text"].items() if k != "_pending"]
        problems = safety_service.check_steps(all_text)
        if problems:
            raise HTTPException(422, {"message": "Translation rejected by safety filter", "problems": problems})
    if not approve and not (note or "").strip():
        raise HTTPException(422, "Give a reason when rejecting a card")
    ts = now_iso()
    with db() as conn:
        conn.execute("UPDATE fault_cards SET status=?, approved_by=?, approved_at=?, review_note=?, steps=? WHERE id=?",
                     ("APPROVED" if approve else "REJECTED", actor, ts, note, json.dumps(steps, ensure_ascii=False), cid))
        if card["origin_incident_id"]:
            # The learning loop shows up on the incident it came from.
            conn.execute("INSERT INTO audit (incident_id,from_status,to_status,actor,role,note,code,meta,at)"
                         " SELECT id,status,status,?,?,?,?,?,? FROM incidents WHERE id=?",
                         (actor, role, f"{'Approved' if approve else 'Rejected'} card {cid}",
                          "card_approved" if approve else "card_rejected",
                          json.dumps({"card": cid, "note": note}, ensure_ascii=False), ts, card["origin_incident_id"]))
    return get_card(cid)


def card_summary(card: dict, lang: str) -> dict:
    return {"id": card["id"], "title": tr(card["title"], lang), "status": card["status"], "origin": card["origin"]}
