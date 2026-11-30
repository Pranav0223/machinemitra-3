"""Incident lifecycle, fault-card matching and the safety-gated procedure engine.

All state changes go through `transition()`, which validates the move against
TRANSITIONS and ROLE_RULES and writes an audit row. The frontend never sets
status directly. An operator can never close an incident: only an engineer
can move it to RESOLVED.
"""
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from .. import config
from ..database import db, now_iso, row_to_dict, rows
from . import language_service as lang_svc
from . import retrieval_service, safety_service
from .messages import msg, tr

PLANT_TZ = ZoneInfo("Asia/Kolkata")

TRANSITIONS: dict[str, set[str]] = {
    "REPORTED": {"UNDER_REVIEW", "ESCALATED"},
    "UNDER_REVIEW": {"ESCALATED", "PENDING_VERIFICATION"},
    "PENDING_VERIFICATION": {"ACKNOWLEDGED", "RESOLVED", "ESCALATED"},
    "ESCALATED": {"ACKNOWLEDGED"},
    "ACKNOWLEDGED": {"IN_PROGRESS", "RESOLVED"},
    "IN_PROGRESS": {"RESOLVED"},
    "RESOLVED": {"HANDED_OVER"},
    "HANDED_OVER": set(),
}
# Who may move an incident INTO a state.
ROLE_RULES: dict[str, set[str]] = {
    "UNDER_REVIEW": {"operator", "system"},
    "PENDING_VERIFICATION": {"operator", "system"},
    "ESCALATED": {"operator", "engineer", "supervisor", "system"},
    "ACKNOWLEDGED": {"engineer"},
    "IN_PROGRESS": {"engineer"},
    "RESOLVED": {"engineer"},
    "HANDED_OVER": {"operator", "engineer", "supervisor"},
}
OPEN_STATES = {"REPORTED", "UNDER_REVIEW", "PENDING_VERIFICATION", "ESCALATED", "ACKNOWLEDGED", "IN_PROGRESS"}


def current_shift(at: datetime | None = None) -> str:
    h = (at or datetime.now(PLANT_TZ)).astimezone(PLANT_TZ).hour
    for name, (start, end) in config.SHIFTS.items():
        if (start <= h < end) if start < end else (h >= start or h < end):
            return name
    return "A"


# ---------------------------------------------------------------- queries

def machines() -> list[dict]:
    with db() as conn:
        return rows(conn.execute("SELECT * FROM machines ORDER BY id"))


def get_machine(mid: str) -> dict:
    with db() as conn:
        m = row_to_dict(conn.execute("SELECT * FROM machines WHERE id=?", (mid,)).fetchone())
    if not m:
        raise HTTPException(404, f"Unknown machine '{mid}'")
    return m


def get_card(card_id: str | None) -> dict | None:
    if not card_id:
        return None
    with db() as conn:
        return row_to_dict(conn.execute("SELECT * FROM fault_cards WHERE id=?", (card_id,)).fetchone())


def get_incident(iid: str, full: bool = True) -> dict:
    with db() as conn:
        inc = row_to_dict(conn.execute("SELECT * FROM incidents WHERE id=?", (iid,)).fetchone())
        if not inc:
            raise HTTPException(404, f"Unknown incident '{iid}'")
        if full:
            inc["checks"] = rows(conn.execute("SELECT * FROM checks WHERE incident_id=? ORDER BY id", (iid,)))
            inc["history"] = rows(conn.execute("SELECT * FROM audit WHERE incident_id=? ORDER BY id", (iid,)))
    if full:
        inc["fault_card"] = get_card(inc["fault_card_id"])
        inc["machine"] = get_machine(inc["machine_id"])
        inc["sources"] = retrieval_service.search(inc["machine_id"], inc["alarm_code"], inc["symptoms"])
        inc["repeat_count_7d"] = repeat_count(inc["machine_id"], inc["alarm_code"], inc["symptoms"], exclude=iid)
    return inc


def list_incidents(status=None, machine_id=None, shift=None, severity=None, date=None) -> list[dict]:
    q, args = "SELECT * FROM incidents WHERE 1=1", []
    for col, val in (("status", status), ("machine_id", machine_id), ("shift", shift), ("severity", severity)):
        if val:
            q += f" AND {col}=?"
            args.append(val)
    if date:
        q += " AND substr(created_at,1,10)=?"
        args.append(date)
    with db() as conn:
        return rows(conn.execute(q + " ORDER BY created_at DESC", args))


def repeat_count(machine_id: str, alarm: str | None, symptoms: list[str], exclude: str | None = None) -> int:
    """How many other incidents on this machine had the same alarm (or same symptoms) in 7 days."""
    with db() as conn:
        recent = rows(conn.execute(
            "SELECT id, alarm_code, symptoms FROM incidents WHERE machine_id=? AND created_at >= datetime('now','-7 days')",
            (machine_id,)))
    n = 0
    for r in recent:
        if r["id"] == exclude:
            continue
        if (alarm and r["alarm_code"] == alarm) or (not alarm and set(r["symptoms"]) & set(symptoms)):
            n += 1
    return n


# ---------------------------------------------------------------- matching

def match_card(machine_id: str, alarm: str | None, symptoms: list[str]) -> dict | None:
    """Pick the best APPROVED card. Alarm code match dominates; symptoms break ties.

    Cards learned from engineer fixes win ties over manual cards, because they
    capture what actually fixed this fault on this floor.
    """
    with db() as conn:
        cards = rows(conn.execute(
            "SELECT * FROM fault_cards WHERE machine_id=? AND status='APPROVED'", (machine_id,)))
    best, best_score = None, 0.0
    for c in cards:
        score = 0.0
        if alarm and c["alarm_code"]:
            if c["alarm_code"] != alarm:
                continue                       # wrong alarm: never use this card
            score += 10
        overlap = len(set(c["symptoms"]) & set(symptoms))
        score += overlap
        if not c["alarm_code"] and overlap == 0:
            continue                           # symptom-only card needs a symptom match
        if c["origin"] == "ENGINEER_FIX":
            score += 0.5
        if score > best_score:
            best, best_score = c, score
    return best


def document_id(name: str | None, revision: str | None) -> int | None:
    if not name or not revision:
        return None
    with db() as conn:
        r = conn.execute("SELECT id FROM documents WHERE name=? AND revision=?", (name, revision)).fetchone()
    return r[0] if r else None


def card_brief(card: dict | None, lang: str) -> dict | None:
    """What the operator needs to trust a card: who approved it, when, and where it came from."""
    if not card:
        return None
    return {
        "id": card["id"], "title": tr(card["title"], lang), "alarm_code": card["alarm_code"],
        "approved_by": card["approved_by"], "approved_at": card.get("approved_at"),
        "origin": card["origin"], "origin_incident_id": card["origin_incident_id"],
        "source_doc": card["source_doc"], "source_revision": card["source_revision"],
        "source_page": card["source_page"], "document_id": document_id(card["source_doc"], card["source_revision"]),
        "steps": len(card["steps"]), "gates": sum(1 for s in card["steps"] if s["kind"] == "gate"),
        "plan": [{"kind": s["kind"], "part": s.get("part")} for s in card["steps"]],
        "likely_cause": tr(card["likely_cause"], lang), "warning": tr(card["warning"], lang),
    }


def understand(text: str, language: str, machine_id: str | None) -> dict:
    """Extract structured fields + clarification questions. Nothing is saved."""
    ms = machines()
    detected = lang_svc.detect_machine(text, ms)
    mid = machine_id or detected
    alarm = lang_svc.extract_alarm_code(text)
    symptoms = lang_svc.extract_symptoms(text)
    questions = []
    if not mid:
        questions.append(msg("ask_machine", language))
    if not alarm and not symptoms:
        questions.append(msg("ask_symptom", language))
    elif not alarm:
        questions.append(msg("ask_alarm", language))
    card = match_card(mid, alarm, symptoms) if mid else None
    return {
        "machine_id": mid,
        "machine_detected_from_speech": detected,
        "machine_mismatch": bool(machine_id and detected and detected != machine_id),
        "alarm_code": alarm,
        "symptoms": symptoms,
        "symptom_labels": [lang_svc.label(s, language) for s in symptoms],
        "safety_critical": safety_service.is_safety_critical(symptoms),
        "danger_words": lang_svc.danger_words(text),
        "spoken_language": lang_svc.detect_language(text),
        "clarification_questions": questions,
        "matched_card": card_brief(card, language),
        "sources": retrieval_service.search(mid, alarm, symptoms) if mid else None,
        "repeat_count_7d": repeat_count(mid, alarm, symptoms) if mid else 0,
    }


# ---------------------------------------------------------------- lifecycle

def transition(conn, inc: dict, to: str, actor: str, role: str, note: str | None = None,
               code: str | None = None, meta: dict | None = None, at: str | None = None) -> None:
    """The ONLY way an incident changes status. Checks the allowed-transitions
    table and the role rules, then writes an audit row. `code` + `meta` let the
    UI show the reason in the reader's language."""
    frm = inc["status"]
    if to not in TRANSITIONS.get(frm, set()):
        raise HTTPException(409, f"Invalid transition {frm} -> {to}")
    if role not in ROLE_RULES.get(to, set()):
        raise HTTPException(403, f"Role '{role}' cannot move an incident to {to}")
    ts = at or now_iso()
    conn.execute("UPDATE incidents SET status=?, updated_at=? WHERE id=?", (to, ts, inc["id"]))
    conn.execute("INSERT INTO audit (incident_id,from_status,to_status,actor,role,note,code,meta,at) VALUES (?,?,?,?,?,?,?,?,?)",
                 (inc["id"], frm, to, actor, role, note, code, json.dumps(meta, ensure_ascii=False) if meta else None, ts))
    inc["status"] = to


def _next_id(conn) -> str:
    n = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] + 1
    while conn.execute("SELECT 1 FROM incidents WHERE id=?", (f"INC-{n:04d}",)).fetchone():
        n += 1
    return f"INC-{n:04d}"


def _step_prompt(card: dict, idx: int, lang: str) -> dict | None:
    if not card or idx >= len(card["steps"]):
        return None
    s = card["steps"][idx]
    return {"index": idx, "total": len(card["steps"]), "id": s["id"], "kind": s["kind"],
            "text": tr(s["text"], lang), "say": tr(s.get("say"), lang) if s.get("say") else None,
            "rule": s.get("rule"), "source_page": s.get("source_page"), "part": s.get("part"),
            # True when this language is still a fallback copy waiting for a reviewed translation
            "translation_pending": lang in (s["text"].get("_pending") or [])}


def create_incident(data: dict, actor: str, role: str) -> dict:
    """Persist a confirmed report and start guidance (or escalate at once)."""
    if role != "operator":
        raise HTTPException(403, "Only an operator reports a fault in this prototype")
    get_machine(data["machine_id"])
    lang = data["language"]
    symptoms = [s for s in data["symptoms"] if s in lang_svc.SYMPTOM_LEXICON]
    # Re-check the raw transcript on the server: a danger word escalates even if
    # the client dropped it from the symptom list.
    danger = lang_svc.danger_words(data["transcript"])
    symptoms = list(dict.fromkeys(symptoms + [d["symptom"] for d in danger]))
    critical = safety_service.is_safety_critical(symptoms)
    card = None if critical else match_card(data["machine_id"], data.get("alarm_code"), symptoms)
    ts = now_iso()
    with db() as conn:
        iid = _next_id(conn)
        conn.execute(
            "INSERT INTO incidents (id,machine_id,reporter,shift,language,transcript,transcript_source,spoken_language,alarm_code,symptoms,"
            "severity,production_impact,fault_card_id,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (iid, data["machine_id"], actor, current_shift(), lang, data["transcript"], data["transcript_source"],
             lang_svc.detect_language(data["transcript"]),
             data.get("alarm_code"), json.dumps(symptoms), "safety_critical" if critical else "normal",
             data.get("production_impact"), card["id"] if card else None, "REPORTED", ts, ts))
        typed = data["transcript_source"] == "manual"
        conn.execute("INSERT INTO audit (incident_id,from_status,to_status,actor,role,note,code,meta,at) VALUES (?,?,?,?,?,?,?,?,?)",
                     (iid, None, "REPORTED", actor, role,
                      "Reported by typing (manual input)" if typed else f"Reported by voice ({data['transcript_source']} speech recognition)",
                      "reported_typed" if typed else "reported_voice", json.dumps({"source": data["transcript_source"]}), ts))
        inc = {"id": iid, "status": "REPORTED"}
        if critical:
            words = [d["word"] for d in danger] or [lang_svc.label(s, "en") for s in symptoms if s in lang_svc.SAFETY_CRITICAL]
            transition(conn, inc, "ESCALATED", "MachineMitra", "system", f"Safety-critical words {words}: checks skipped",
                       code="danger", meta={"words": words})
            say = msg("safety_critical", lang, machine=data["machine_id"])
        elif not card:
            transition(conn, inc, "ESCALATED", "MachineMitra", "system", "No approved procedure for this fault", code="no_card")
            say = msg("no_card", lang)
        else:
            transition(conn, inc, "UNDER_REVIEW", actor, role, f"Guided checks started with {card['id']}",
                       code="card_matched", meta={"card": card["id"], "origin": card["origin"],
                                                  "origin_incident": card["origin_incident_id"]})
            say = msg("card_found", lang, title=tr(card["title"], lang))
            if card["origin"] == "ENGINEER_FIX":
                say += " " + msg("learned_card", lang, incident=card["origin_incident_id"], approver=card["approved_by"])
    return {"incident": get_incident(iid), "say": say, "step": _step_prompt(card, 0, lang) if card else None,
            "warning": tr(card["warning"], lang) if card else None, "card": card_brief(card, lang),
            "danger": [d["word"] for d in danger] if critical else None}


def answer_step(iid: str, utterance: str, via: str, actor: str, role: str) -> dict:
    """Advance the guided procedure by one spoken (or tapped) answer."""
    inc = get_incident(iid, full=False)
    if inc["status"] != "UNDER_REVIEW":
        raise HTTPException(409, f"{iid} is not in guided checks (status {inc['status']})")
    card = get_card(inc["fault_card_id"])
    lang = inc["language"]
    idx = inc["procedure_step"]
    step = card["steps"][idx]
    text_en = tr(step["text"], "en")
    ts = now_iso()

    def log(answer: str):
        conn.execute("INSERT INTO checks (incident_id,step_id,step_text,kind,answer,utterance,actor,at) VALUES (?,?,?,?,?,?,?,?)",
                     (iid, step["id"], text_en, step["kind"], answer, f"[{via}] {utterance}", actor, ts))

    with db() as conn:
        # A safety-critical word at any point stops everything.
        danger = lang_svc.danger_words(utterance)
        if danger:
            log("safety_stop")
            syms = sorted(set(inc["symptoms"]) | {d["symptom"] for d in danger})
            conn.execute("UPDATE incidents SET severity='safety_critical', symptoms=? WHERE id=?",
                         (json.dumps(syms), iid))
            words = [d["word"] for d in danger]
            transition(conn, inc, "ESCALATED", "MachineMitra", "system",
                       f"Safety-critical words during checks: {words}", code="danger",
                       meta={"words": words, "step": step["id"]})
            return {"say": msg("safety_critical", lang, machine=inc["machine_id"]), "step": None, "done": True,
                    "danger": words, "incident": None, "_iid": iid}

        if lang_svc.is_repeat(utterance):
            # Not an answer: read the same step again, nothing is recorded.
            return {"say": tr(step["text"], lang), "step": _step_prompt(card, idx, lang), "done": False,
                    "repeat": True, "_iid": iid}

        if step["kind"] == "gate":
            if lang_svc.matches_gate(utterance, step["gate_phrases"]):
                log("confirmed")
                outcome = "advance"
            else:
                log("refused")
                return {"say": msg("gate_refused", lang, phrase=tr(step["say"], lang)),
                        "step": _step_prompt(card, idx, lang), "done": False, "gate_blocked": True, "_iid": iid}
        else:
            ans = lang_svc.parse_answer(utterance)
            if ans is None:
                return {"say": msg("unclear", lang), "step": _step_prompt(card, idx, lang), "done": False, "_iid": iid}
            log(ans)
            if step["kind"] == "final":
                if ans == "yes":
                    transition(conn, inc, "PENDING_VERIFICATION", actor, role, "Operator reports machine working after checks",
                               code="machine_working")
                    return {"say": msg("pending_verification", lang, incident=iid), "step": None, "done": True, "_iid": iid}
                transition(conn, inc, "ESCALATED", actor, role, "Fault persists after all approved checks",
                           code="fault_persists", meta={"step": step["id"]})
                return {"say": msg("fault_persists", lang, incident=iid), "step": None, "done": True, "_iid": iid}
            if ans == "no":
                transition(conn, inc, "ESCALATED", actor, role, f"Check failed: {text_en}",
                           code="check_failed", meta={"step": step["id"]})
                return {"say": msg("check_failed", lang, incident=iid), "step": None, "done": True, "_iid": iid}
            outcome = "advance"

        if outcome == "advance":
            conn.execute("UPDATE incidents SET procedure_step=?, updated_at=? WHERE id=?", (idx + 1, ts, iid))
    nxt = _step_prompt(card, idx + 1, lang)
    return {"say": nxt["text"] if nxt else "", "step": nxt, "done": False, "_iid": iid}


def escalate_manually(iid: str, actor: str, role: str, note: str | None) -> dict:
    inc = get_incident(iid, full=False)
    with db() as conn:
        transition(conn, inc, "ESCALATED", actor, role, note or "Escalated manually", code="manual_escalation",
                   meta={"step": inc["procedure_step"]})
    return {"say": msg("escalated_manual", inc["language"], incident=iid)}


def change_status(iid: str, to: str, actor: str, role: str, note: str | None, code: str | None = None) -> None:
    inc = get_incident(iid, full=False)
    with db() as conn:
        transition(conn, inc, to, actor, role, note, code=code or to.lower())


def resolve(iid: str, data: dict, actor: str, role: str) -> dict:
    """Engineer-only closure. Optionally proposes a new fault card from the fix."""
    inc = get_incident(iid, full=False)
    if role != "engineer":
        raise HTTPException(403, "Only a maintenance engineer can resolve an incident")
    if not data.get("diagnosis") or not data.get("corrective_action"):
        raise HTTPException(422, "Diagnosis and corrective action are required to resolve")
    if data.get("propose_card"):
        from . import card_service
        card_service.validate_proposal(inc, data["propose_card"])  # refuse before the incident is closed
    with db() as conn:
        conn.execute("UPDATE incidents SET diagnosis=?, corrective_action=?, follow_up=?, resolved_by=? WHERE id=?",
                     (data["diagnosis"], data["corrective_action"], data.get("follow_up"), actor, iid))
        transition(conn, inc, "RESOLVED", actor, role, f"Resolved: {data['corrective_action']}", code="resolved")
    proposal = None
    if data.get("propose_card"):
        from . import card_service
        proposal = card_service.propose_from_fix(get_incident(iid, full=False), data["propose_card"], actor)
        with db() as conn:
            conn.execute("INSERT INTO audit (incident_id,from_status,to_status,actor,role,note,code,meta,at) VALUES (?,?,?,?,?,?,?,?,?)",
                         (iid, "RESOLVED", "RESOLVED", actor, role, f"Proposed {proposal['id']} as a new fault card",
                          "card_proposed", json.dumps({"card": proposal["id"]}), now_iso()))
    return {"incident": get_incident(iid), "proposed_card": proposal}
