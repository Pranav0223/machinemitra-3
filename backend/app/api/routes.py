"""REST API. Every write endpoint takes the actor from headers and relies on
service-layer checks for roles and valid state transitions."""
import re
from collections import Counter
from datetime import datetime
from statistics import median
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .. import config
from ..database import db, rows
from ..schemas import (Actor, AnswerIn, CardReviewIn, ExplainIn, HandoverIn, IncidentIn, NoteIn,
                       ResolutionIn, StatusIn, TTSIn, UnderstandIn, get_actor)
from ..seed import DEMO_USERS, PLANT
from ..services import card_service, handover_service, incident_service as svc, providers, retrieval_service
from ..services.messages import STATUS_LABELS, tr

router = APIRouter(prefix="/api")


# --------------------------------------------------------------- meta
@router.get("/health")
def health():
    return {"ok": True, "plant": PLANT, "demo_data": True, "providers": config.provider_status(),
            "shift": svc.current_shift()}


@router.post("/demo/reset")
def demo_reset():
    """Wipe every record and reload the fictional demo plant, so the demo can be replayed."""
    from ..database import wipe
    from ..seed import seed
    wipe()
    seed(force=True)
    return {"ok": True, "note": "Demo data reloaded (fictional plant)."}


@router.get("/users")
def users():
    return {"users": DEMO_USERS, "note": "Demo identities. Role rules are enforced by the server."}


# --------------------------------------------------------------- machines & documents
@router.get("/machines")
def list_machines():
    return svc.machines()


@router.get("/machines/{machine_id}")
def machine(machine_id: str):
    m = svc.get_machine(machine_id)
    m["documents"] = retrieval_service.documents_for(machine_id)
    m["cards"] = card_service.list_cards(status="APPROVED", machine_id=machine_id)
    return m


@router.get("/documents")
def documents():
    return retrieval_service.documents_for()


@router.get("/documents/{doc_id}/file")
def document_file(doc_id: int):
    with db() as conn:
        d = conn.execute("SELECT filename FROM documents WHERE id=?", (doc_id,)).fetchone()
    if not d:
        raise HTTPException(404, "Unknown document")
    path = config.DOCS_DIR / d["filename"]
    if not path.exists():
        raise HTTPException(404, "File missing on server")
    return FileResponse(path, media_type="application/pdf", filename=d["filename"])


@router.post("/documents/upload")
async def upload(file: UploadFile = File(...), machine_id: str = Form(...), name: str = Form(...),
                 revision: str = Form(...), actor: Actor = Depends(get_actor)):
    if actor.role != "supervisor":
        raise HTTPException(403, "Only a supervisor can upload approved documents")
    svc.get_machine(machine_id)
    if not re.fullmatch(r"[A-Za-z0-9]{1,4}", revision):
        raise HTTPException(422, "Revision must be 1-4 letters/digits, e.g. C")
    data = await file.read()
    if not data:
        raise HTTPException(422, "Uploaded file is empty")
    if not data.startswith(b"%PDF"):
        raise HTTPException(422, "Only PDF files are supported")
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(file.filename or "upload.pdf").name)
    path = config.DOCS_DIR / f"{machine_id}_{revision}_{safe}"
    config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    try:
        info = retrieval_service.index_document(machine_id, name, revision, path, is_sample=False)
    except ValueError as e:
        path.unlink(missing_ok=True)
        raise HTTPException(422, str(e))
    except Exception:
        path.unlink(missing_ok=True)
        raise HTTPException(422, "Could not read this PDF")
    return {"document": info, "note": "Indexed for retrieval. Operator guidance still comes only from approved fault cards."}


@router.get("/sop/search")
def sop_search(machine_id: str, q: str = "", alarm_code: str | None = None):
    svc.get_machine(machine_id)
    return retrieval_service.search(machine_id, alarm_code, [], extra=q, k=5)


# --------------------------------------------------------------- voice (optional server providers)
@router.post("/voice/transcribe")
async def transcribe(file: UploadFile = File(...), language: str = Form("te")):
    data = await file.read()
    if not data:
        raise HTTPException(422, "Empty audio")
    try:
        text = providers.sarvam_transcribe(data, file.filename or "audio.webm", file.content_type, language)
    except providers.ProviderUnavailable as e:
        return {"available": False, "reason": str(e), "fallback": "Use browser speech or type the report."}
    return {"available": True, "transcript": text, "source": "sarvam"}


@router.post("/voice/tts")
def tts(body: TTSIn):
    try:
        audio = providers.sarvam_tts(body.text, body.language)
    except providers.ProviderUnavailable as e:
        return {"available": False, "reason": str(e), "fallback": "browser speechSynthesis or on-screen text"}
    return {"available": True, "audio_base64": audio, "format": "wav"}


# --------------------------------------------------------------- understanding & incidents
@router.post("/understand")
def understand(body: UnderstandIn):
    if body.machine_id:
        svc.get_machine(body.machine_id)
    return svc.understand(body.text, body.language, body.machine_id)


@router.post("/incidents", status_code=201)
def create_incident(body: IncidentIn, actor: Actor = Depends(get_actor)):
    if not body.alarm_code and not body.symptoms:
        raise HTTPException(422, "Provide an alarm code or at least one symptom")
    return svc.create_incident(body.model_dump(), actor.name, actor.role)


@router.get("/incidents")
def incidents(status: str | None = None, machine_id: str | None = None, shift: str | None = None,
              severity: str | None = None, date: str | None = None):
    return svc.list_incidents(status, machine_id, shift, severity, date)


@router.get("/incidents/{iid}")
def incident(iid: str):
    return svc.get_incident(iid)


@router.post("/incidents/{iid}/answer")
def answer(iid: str, body: AnswerIn, actor: Actor = Depends(get_actor)):
    if actor.role != "operator":
        raise HTTPException(403, "Only the operator answers guided checks")
    out = svc.answer_step(iid, body.utterance, body.via, actor.name, actor.role)
    out.pop("_iid", None)
    out["incident"] = svc.get_incident(iid)
    return out


@router.post("/incidents/{iid}/escalate")
def escalate(iid: str, body: NoteIn, actor: Actor = Depends(get_actor)):
    out = svc.escalate_manually(iid, actor.name, actor.role, body.note)
    out["incident"] = svc.get_incident(iid)
    return out


@router.post("/incidents/{iid}/engineer-acknowledgement")
def acknowledge(iid: str, body: NoteIn, actor: Actor = Depends(get_actor)):
    svc.change_status(iid, "ACKNOWLEDGED", actor.name, actor.role, body.note or "Engineer acknowledged")
    return svc.get_incident(iid)


@router.patch("/incidents/{iid}/status")
def set_status(iid: str, body: StatusIn, actor: Actor = Depends(get_actor)):
    svc.change_status(iid, body.status, actor.name, actor.role, body.note)
    return svc.get_incident(iid)


@router.post("/incidents/{iid}/resolution")
def resolution(iid: str, body: ResolutionIn, actor: Actor = Depends(get_actor)):
    data = body.model_dump()
    return svc.resolve(iid, data, actor.name, actor.role)


@router.post("/troubleshooting/explain")
def explain(body: ExplainIn):
    """Optional LLM rephrasing of the CURRENT approved step."""
    inc = svc.get_incident(body.incident_id)
    card = inc["fault_card"]
    if inc["status"] != "UNDER_REVIEW" or not card:
        raise HTTPException(409, "No active guided step")
    step = card["steps"][inc["procedure_step"]]
    try:
        return {"available": True, **providers.explain_step(tr(step["text"], inc["language"]), inc["language"])}
    except providers.ProviderUnavailable as e:
        return {"available": False, "reason": str(e), "text": tr(step["text"], inc["language"])}


# --------------------------------------------------------------- fault cards (fix -> card loop)
@router.get("/cards")
def cards(status: str | None = None, machine_id: str | None = None):
    return card_service.list_cards(status, machine_id)


@router.post("/cards/{cid}/review")
def review_card(cid: str, body: CardReviewIn, actor: Actor = Depends(get_actor)):
    return card_service.review(cid, body.approve, actor.name, actor.role, body.translations, body.note)


@router.get("/cards/{cid}")
def card(cid: str):
    return card_service.with_related(card_service.get_card(cid))


@router.post("/cards/{cid}/draft-translations")
def draft_translations(cid: str, actor: Actor = Depends(get_actor)):
    """Optional: LLM drafts missing translations for the supervisor to review."""
    if actor.role != "supervisor":
        raise HTTPException(403, "Only a supervisor reviews translations")
    card = card_service.get_card(cid)
    drafts = {}
    try:
        for s in card["steps"]:
            pend = s["text"].get("_pending", [])
            if not pend:
                continue
            src = next(l for l in ("en", "hi", "te") if l not in pend)
            drafts[s["id"]] = {l: providers.translate_for_review(s["text"][src], src, l) for l in pend}
    except providers.ProviderUnavailable as e:
        return {"available": False, "reason": str(e), "drafts": {}}
    return {"available": True, "drafts": drafts, "label": "AI draft - review before approving"}


# --------------------------------------------------------------- handovers
@router.post("/handovers/generate", status_code=201)
def gen_handover(body: HandoverIn, actor: Actor = Depends(get_actor)):
    return handover_service.generate(body.language, actor.name)


@router.get("/handovers")
def handovers():
    return handover_service.list_all()


@router.get("/handovers/{hid}")
def handover(hid: str):
    return handover_service.get(hid)


@router.post("/handovers/{hid}/acknowledge")
def ack_handover(hid: str, actor: Actor = Depends(get_actor)):
    return handover_service.acknowledge(hid, actor.name, actor.role)


# --------------------------------------------------------------- dashboard
@router.get("/dashboard/summary")
def summary():
    incs = svc.list_incidents()
    by_status = Counter(i["status"] for i in incs)
    by_machine = Counter(i["machine_id"] for i in incs)
    repeats = Counter((i["machine_id"], i["alarm_code"] or "+".join(sorted(i["symptoms"]))) for i in incs)
    with db() as conn:
        recent = rows(conn.execute("SELECT * FROM audit ORDER BY at DESC, id DESC LIMIT 12"))
        audit = rows(conn.execute("SELECT incident_id, to_status, at FROM audit ORDER BY at, id"))
    # Median minutes from escalation to engineer acknowledgement, from audit rows.
    esc, waits = {}, []
    for a in audit:
        if a["to_status"] in ("ESCALATED", "PENDING_VERIFICATION") and a["incident_id"] not in esc:
            esc[a["incident_id"]] = a["at"]
        elif a["to_status"] == "ACKNOWLEDGED" and a["incident_id"] in esc:
            waits.append((datetime.fromisoformat(a["at"]) - datetime.fromisoformat(esc.pop(a["incident_id"]))).total_seconds() / 60)
    closed = by_status["RESOLVED"] + by_status["HANDED_OVER"]
    learned = card_service.list_cards(status="APPROVED")
    repeat_ids: dict = {}
    for i in incs:
        repeat_ids.setdefault((i["machine_id"], i["alarm_code"] or "+".join(sorted(i["symptoms"]))), []).append(i["id"])
    return {
        "median_ack_minutes": round(median(waits), 1) if waits else None,
        "ack_samples": len(waits),
        "handover_coverage": round(100 * by_status["HANDED_OVER"] / closed) if closed else None,
        "closed": closed,
        "learned_cards": sum(1 for c in learned if c["origin"] == "ENGINEER_FIX"),
        "approved_cards": len(learned),
        "total": len(incs),
        "open": sum(by_status[s] for s in svc.OPEN_STATES),
        "escalated": by_status["ESCALATED"],
        "pending_ack": by_status["ESCALATED"],
        "pending_verification": by_status["PENDING_VERIFICATION"],
        "resolved": by_status["RESOLVED"] + by_status["HANDED_OVER"],
        "safety_critical_open": sum(1 for i in incs if i["severity"] == "safety_critical" and i["status"] in svc.OPEN_STATES),
        "by_status": {s: by_status[s] for s in STATUS_LABELS},
        "by_machine": dict(by_machine),
        "repeated_faults": [{"machine_id": m, "fault": f, "count": n, "incident_ids": repeat_ids[(m, f)]}
                            for (m, f), n in repeats.items() if n > 1],
        "proposed_cards": len(card_service.list_cards(status="PROPOSED")),
        "recent_activity": recent,
        "demo_data_notice": "All plant data is fictional demonstration data.",
    }
