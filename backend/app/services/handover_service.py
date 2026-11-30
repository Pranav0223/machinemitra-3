"""Shift handover built ONLY from saved incident records.

Deterministic templates (no LLM), so the handover can never invent completed
work or pending actions. It contains every open incident plus incidents
resolved since the last acknowledged handover. Acknowledging it moves those
resolved incidents to HANDED_OVER; open incidents stay open and therefore
reappear in the next handover until someone closes them.
"""
import json
from datetime import datetime, timedelta

from fastapi import HTTPException

from ..database import db, now_iso, row_to_dict, rows
from . import language_service as lang_svc
from .incident_service import OPEN_STATES, PLANT_TZ, current_shift, get_card, transition
from .messages import STATUS_LABELS, msg, tr


def _item(inc: dict, checks: list[dict], lang: str) -> dict:
    problem = []
    if inc["alarm_code"]:
        problem.append(msg("alarm", lang, code=inc["alarm_code"]))
    problem += [lang_svc.label(s, lang) for s in inc["symptoms"]]

    actions = [msg("reported_by", lang, who=inc["reporter"])]
    passed = [c for c in checks if c["answer"] in ("yes", "confirmed")]
    failed = [c for c in checks if c["answer"] in ("no", "safety_stop")]
    if passed:
        actions.append(msg("checks_done", lang, n=len(passed)))
    for c in failed:
        if c["kind"] == "final":
            actions.append(msg("ho_fault_persisted", lang))
            continue
        card = get_card(inc["fault_card_id"])
        step = next((s for s in (card or {}).get("steps", []) if s["id"] == c["step_id"]), None)
        actions.append(msg("ho_check_failed", lang, step=tr(step["text"], lang) if step else c["step_text"]))
    if inc["corrective_action"]:
        actions.append(msg("engineer_fix", lang, who=inc["resolved_by"], action=inc["corrective_action"]))

    st = inc["status"]
    if st in ("ESCALATED", "ACKNOWLEDGED", "IN_PROGRESS"):
        pending, owner = msg("pending_inspect", lang), msg("owner_maint", lang)
    elif st == "PENDING_VERIFICATION":
        pending, owner = msg("pending_verify", lang), msg("owner_maint", lang)
    elif st == "UNDER_REVIEW":
        pending, owner = msg("pending_checks", lang), msg("owner_operator", lang)
    elif inc["follow_up"]:
        pending, owner = msg("pending_followup", lang, text=inc["follow_up"]), msg("owner_maint", lang)
    else:
        pending, owner = msg("none_pending", lang), "-"

    return {
        "incident_id": inc["id"], "machine_id": inc["machine_id"],
        "safety_critical": inc["severity"] == "safety_critical",
        "problem": ", ".join(problem), "actions": actions,
        "status": st, "status_label": tr(STATUS_LABELS[st], lang),
        "pending": pending, "owner": owner,
    }


def generate(language: str, actor: str, shift: str | None = None, at: str | None = None) -> dict:
    """Group saved records into: still open (always carried forward), resolved
    since the last acknowledged handover, repeat faults (7 days) and fault cards
    approved since the last handover. Every line points at a record."""
    created = at or now_iso()
    with db() as conn:
        last = conn.execute(
            "SELECT acknowledged_at FROM handovers WHERE acknowledged_at IS NOT NULL ORDER BY acknowledged_at DESC LIMIT 1"
        ).fetchone()
        # No earlier handover: treat the last 8 hours as "this shift".
        since = last[0] if last else (datetime.fromisoformat(created) - timedelta(hours=8)).isoformat()
        incs = rows(conn.execute(
            f"SELECT * FROM incidents WHERE status IN ({','.join('?' * len(OPEN_STATES))})"
            " OR (status='RESOLVED') ORDER BY severity DESC, created_at", list(OPEN_STATES)))
        items, n_records = [], 0
        for inc in incs:
            checks = rows(conn.execute("SELECT * FROM checks WHERE incident_id=? ORDER BY id", (inc["id"],)))
            n_records += 1 + len(checks) + conn.execute("SELECT COUNT(*) FROM audit WHERE incident_id=?",
                                                        (inc["id"],)).fetchone()[0]
            items.append(_item(inc, checks, language))
        week = rows(conn.execute("SELECT id, machine_id, alarm_code, symptoms FROM incidents"
                                 " WHERE created_at >= datetime(?, '-7 days') ORDER BY created_at", (created,)))
        groups: dict = {}
        for r in week:
            key = (r["machine_id"], r["alarm_code"] or "+".join(sorted(r["symptoms"])))
            groups.setdefault(key, []).append(r["id"])
        repeats = []
        for (mid, fault), ids in groups.items():
            if len(ids) > 1:
                label = msg("alarm", language, code=fault) if fault.isdigit() else ", ".join(
                    lang_svc.label(x, language) for x in fault.split("+"))
                repeats.append({"machine_id": mid, "fault": label, "count": len(ids), "incident_ids": ids,
                                "text": msg("repeat_line", language, machine=mid, fault=label, n=len(ids))})
        cards = rows(conn.execute("SELECT * FROM fault_cards WHERE status='APPROVED' AND approved_at > ? ORDER BY approved_at",
                                  (since,)))
        n_records += len(week) + len(cards)
        card_lines = [{"card_id": c["id"], "title": tr(c["title"], language), "approved_by": c["approved_by"],
                       "origin_incident_id": c["origin_incident_id"],
                       "text": msg("card_line", language, card=c["id"], title=tr(c["title"], language),
                                   who=c["approved_by"])} for c in cards]
        shift = shift or current_shift()
        day = datetime.fromisoformat(created).astimezone(PLANT_TZ)
        content = {
            "title": msg("title", language, shift=shift),
            "labels": {k: msg(k, language) for k in ("problem", "actions", "status", "pending", "owner", "safety",
                                                     "sec_open", "sec_resolved", "sec_repeats", "sec_cards", "none")},
            "items": items,
            "sections": {
                "open": [i["incident_id"] for i in items if i["status"] != "RESOLVED"],
                "resolved": [i["incident_id"] for i in items if i["status"] == "RESOLVED"],
                "repeats": repeats,
                "cards": card_lines,
            },
            "record_count": n_records,
            "footer": msg("footer", language, n=n_records),
            "empty_text": msg("empty", language) if not items else None,
            "source": "Generated deterministically from saved incident records (no AI).",
            "resolved_since": since,
        }
        content["speech"] = _speech(content, language)
        hid = f"HO-{day:%Y%m%d}-{shift}-{conn.execute('SELECT COUNT(*) FROM handovers').fetchone()[0] + 1}"
        conn.execute("INSERT INTO handovers (id,shift,shift_date,language,generated_by,content,incident_ids,created_at)"
                     " VALUES (?,?,?,?,?,?,?,?)",
                     (hid, shift, f"{day:%Y-%m-%d}", language, actor,
                      json.dumps(content, ensure_ascii=False), json.dumps([i["incident_id"] for i in items]), created))
    return get(hid)


def _speech(content: dict, lang: str) -> str:
    if not content["items"]:
        return f'{content["title"]}. {content["empty_text"]}'
    L = content["labels"]
    parts = [content["title"] + "."]
    for it in content["items"]:
        parts.append(f'{it["machine_id"]}, {it["incident_id"]}. {L["problem"]}: {it["problem"]}. '
                     f'{L["status"]}: {it["status_label"]}. {L["pending"]}: {it["pending"]}.')
    parts += [r["text"] + "." for r in content["sections"]["repeats"]]
    parts += [c["text"] + "." for c in content["sections"]["cards"]]
    return " ".join(parts)


def get(hid: str) -> dict:
    with db() as conn:
        h = row_to_dict(conn.execute("SELECT * FROM handovers WHERE id=?", (hid,)).fetchone())
    if not h:
        raise HTTPException(404, f"Unknown handover '{hid}'")
    return h


def list_all() -> list[dict]:
    with db() as conn:
        return rows(conn.execute("SELECT * FROM handovers ORDER BY created_at DESC"))


def acknowledge(hid: str, actor: str, role: str, at: str | None = None) -> dict:
    h = get(hid)
    if h["acknowledged_by"]:
        raise HTTPException(409, f"{hid} was already acknowledged by {h['acknowledged_by']}")
    if actor == h["generated_by"]:
        raise HTTPException(409, "The incoming shift must acknowledge, not the person who generated it")
    with db() as conn:
        for iid in h["incident_ids"]:
            inc = row_to_dict(conn.execute("SELECT * FROM incidents WHERE id=?", (iid,)).fetchone())
            if inc and inc["status"] == "RESOLVED":
                transition(conn, inc, "HANDED_OVER", actor, role, f"Included in {hid}", code="handed_over",
                           meta={"handover": hid}, at=at)
        conn.execute("UPDATE handovers SET acknowledged_by=?, acknowledged_at=? WHERE id=?", (actor, at or now_iso(), hid))
    return get(hid)
