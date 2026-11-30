"""SOP retrieval: PDF -> numbered-section chunks -> BM25, scoped to one machine.

Runs fully offline (no embeddings, no keys). Queries are built from the
structured extraction (alarm code + English symptom terms from the lexicon),
which bridges Telugu/Hindi speech to English manuals without translation.
Only the latest revision of each machine's manual is searched; superseded
revisions are reported, never mixed in.
"""
import math
import re
from collections import Counter
from pathlib import Path

import pymupdf

from ..database import db, now_iso, rows
from .language_service import SYMPTOM_LEXICON

SECTION_RE = re.compile(r"^(\d+(?:\.\d+)?)\s+(.*)")
TOKEN_RE = re.compile(r"[a-z0-9]+")
STOP = {"the", "a", "an", "and", "or", "of", "to", "is", "in", "on", "for", "be", "must", "any", "at", "it", "if"}


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP]


def chunk_pdf(path: Path) -> tuple[int, list[dict]]:
    """Split each page into numbered sections; keep page + section metadata."""
    doc = pymupdf.open(path)
    chunks = []
    for pno, page in enumerate(doc, 1):
        heading = None
        current = None
        for line in page.get_text().splitlines():
            line = line.strip()
            if not line or line.startswith("FICTIONAL DEMO") or re.fullmatch(r"Page \d+", line):
                continue
            m = SECTION_RE.match(line)
            if m:
                num, rest = m.groups()
                if "." not in num:            # top-level heading, e.g. "3 Operator Checks"
                    heading = f"{num} {rest}"
                    continue
                current = {"page": pno, "section": f"{num} ({heading or 'General'})", "text": rest}
                chunks.append(current)
            elif current and current["page"] == pno:
                current["text"] += " " + line   # wrapped continuation line
            else:
                current = {"page": pno, "section": heading or "Overview", "text": line}
                chunks.append(current)
    return len(doc), chunks


def revision_key(rev: str) -> tuple:
    return (len(rev), rev.upper())


def index_document(machine_id: str, name: str, revision: str, path: Path, is_sample: bool) -> dict:
    pages, chunks = chunk_pdf(path)
    if not chunks:
        raise ValueError("No text could be extracted from this PDF.")
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO documents (machine_id, name, revision, filename, pages, uploaded_at, is_sample)"
            " VALUES (?,?,?,?,?,?,?)",
            (machine_id, name, revision, path.name, pages, now_iso(), int(is_sample)),
        )
        doc_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO chunks (document_id, machine_id, page, section, text) VALUES (?,?,?,?,?)",
            [(doc_id, machine_id, c["page"], c["section"], c["text"]) for c in chunks],
        )
    return {"id": doc_id, "pages": pages, "chunks": len(chunks)}


def documents_for(machine_id: str | None = None) -> list[dict]:
    with db() as conn:
        if machine_id:
            docs = rows(conn.execute("SELECT * FROM documents WHERE machine_id=? ORDER BY id", (machine_id,)))
        else:
            docs = rows(conn.execute("SELECT * FROM documents ORDER BY machine_id, id"))
    latest: dict[str, str] = {}
    for d in docs:
        if d["machine_id"] not in latest or revision_key(d["revision"]) > revision_key(latest[d["machine_id"]]):
            latest[d["machine_id"]] = d["revision"]
    for d in docs:
        d["is_current"] = d["revision"] == latest[d["machine_id"]]
    return docs


def build_query(alarm_code: str | None, symptoms: list[str], extra: str = "") -> list[str]:
    terms = []
    if alarm_code:
        terms += [alarm_code, alarm_code, "alarm"]          # alarm code weighted double
    for s in symptoms:
        for w in SYMPTOM_LEXICON.get(s, {}).get("en", [])[:3]:
            terms += tokenize(w)
    terms += tokenize(extra)
    return terms


def search(machine_id: str, alarm_code: str | None, symptoms: list[str], extra: str = "", k: int = 3) -> dict:
    docs = documents_for(machine_id)
    current_ids = [d["id"] for d in docs if d["is_current"]]
    superseded = [f'{d["name"]} Rev {d["revision"]}' for d in docs if not d["is_current"]]
    if not current_ids:
        return {"results": [], "superseded": superseded, "note": "No approved document for this machine."}

    with db() as conn:
        q = "SELECT c.*, d.name AS doc_name, d.revision FROM chunks c JOIN documents d ON d.id=c.document_id" \
            f" WHERE c.document_id IN ({','.join('?' * len(current_ids))})"
        chunks = rows(conn.execute(q, current_ids))

    query = build_query(alarm_code, symptoms, extra)
    if not query:
        return {"results": [], "superseded": superseded, "note": "Nothing to search for."}

    # BM25 (k1=1.5, b=0.75) over this machine's current-revision chunks only.
    docs_tokens = [tokenize(c["section"] + " " + c["text"]) for c in chunks]
    n = len(docs_tokens)
    avgdl = sum(map(len, docs_tokens)) / max(n, 1)
    df = Counter(t for toks in docs_tokens for t in set(toks))
    scored = []
    for c, toks in zip(chunks, docs_tokens):
        tf = Counter(toks)
        score = 0.0
        for t in query:
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            score += idf * tf[t] * 2.5 / (tf[t] + 1.5 * (1 - 0.75 + 0.75 * len(toks) / avgdl))
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    results = [
        {"document": c["doc_name"], "revision": c["revision"], "page": c["page"],
         "section": c["section"], "text": c["text"], "score": round(s, 3)}
        for s, c in scored[:k]
    ]
    return {"results": results, "superseded": superseded, "note": None}
