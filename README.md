# MachineMitra

**Speak the fault. Get the plant's approved fix, one safe step at a time.**

MachineMitra is a voice-first fault workflow for CNC operators in small factories.
1. An operator speaks a machine fault in Telugu, Hindi or English (code-mixed is fine).
2. MachineMitra walks them through the plant's **supervisor-approved fault card** step by step, by voice. The card has **safety gates that cannot be skipped**.
3. A danger word, or a fault with no card, skips the checks and goes straight to the engineer.
4. Only an engineer can resolve an incident. The engineer's fix **becomes a new card once a supervisor approves it**, so the same fault is guided next time.
5. The next shift gets a **handover built only from saved records**, in the reader's language.

The product's core is not "voice chat over manuals". It is four things:
- approved cards only;
- safety rules in code;
- a full incident record;
- a learning loop from engineer fix to approved card.

> Built for the Scaler × Wispr Flow *India Runs on Voice* hackathon, Round 2 (Livelihoods & Small Business), team Bharat Vaani.
> All plant data and manuals are **fictional demo data** ("Bharat Precision Components (DEMO)"). They are not instructions for real machinery.

## Quick start (no keys needed)

```bash
docker compose up --build
# open http://localhost:8000 in Chrome or Edge and allow the microphone
```

The app opens on a **How it works** page.
- **Start the 3-minute demo** turns on a step tracker that switches user and screen for each step of the story.
- **System → Reset demo data** reloads the seeded story, so the demo can be replayed.

If you ran an older version before, its saved data stays in the `mm-data` volume. Click **Reset demo data** once, or run `docker compose down -v`.

With no keys, MachineMitra runs fully:
- browser speech recognition and browser text-to-speech;
- rule-based, offline understanding;
- local keyword search over manuals;
- template handovers.

Optional keys go in `.env` (copy `.env.example`):

| Key | Turns on | Without it |
|---|---|---|
| `SARVAM_API_KEY` | Sarvam `saaras:v4` speech-to-text and `bulbul:v3` text-to-speech | Browser Web Speech API. If the device has no voice for the language, the step stays on screen as text. |
| `LLM_API_KEY` (+ `LLM_BASE_URL`, `LLM_MODEL`) | Draft translations of learned cards, for supervisor review only | Supervisor types translations; English is shown until then (flagged) |

No AI ever writes operator guidance. Header → **System** shows the active modes.

### Local development
```bash
cd backend && pip install -r requirements-dev.txt && uvicorn app.main:app --reload   # :8000
cd frontend && npm install && npm run dev                                            # :5173, proxies /api
cd backend && python -m pytest -q                                                   # 33 tests
```

## What a judge sees

The screens change with the demo user. Each role sees only the tabs it can use, and the server enforces the same rules on every action.

| Role | Screens |
|---|---|
| **Operator** (Lakshmi, Telugu) | **Report a fault** and their own recent reports; Shift handover |
| **Engineer** (Ravi Kumar, English) | **Incident queue** with the full record of each incident; Shift handover |
| **Supervisor** (Anita Sharma, English) | **Dashboard**, **Fault cards** (approval queue and library), **Manuals**, Shift handover |

**Picture first, text second.** Every operator screen shows a drawing of the machine (CNC-01 or COMP-02) next to the words:
- **Where to look.** Each approved card step carries a `part` tag (e.g. `coolant`, `isolator`, `drain_valve`), authored with the card, not inferred. The current step's part pulses on the drawing with a "Look here: Coolant sight glass" label; the rest of the machine dims.
- **Stack light (andon).** Green = guided steps running, amber = safety gate, red = danger or escalated. The same light shows on the engineer queue, the dashboard's plant-floor strip and handover items.
- **Alarm display.** The alarm number appears as the controller shows it (`ALM 204`, seven-segment) and on the drawn control panel.
- **Safety signs.** Gates show an ISO-style sign (blue "isolate" disc or red stop octagon) over hazard stripes; danger shows a warning triangle.
- **Step dots** replace "Step N of M": eye = check, lock = gate, flag = final; done steps turn into ticks.
- **Big ✓ / ✗ answers** for gloved hands, next to the mic.
- **Engineer and supervisor views** show where a check failed on the drawing, keep timeline rows to one line (click to expand), and let the engineer choose the part for each proposed step.

**The operator screen is one state-driven panel for a tablet at the machine. It also works at phone width.**
- **Listening.** Big mic, live transcript, and a language pill (te / hi / en / mixed). A small "type instead" link is the typed fallback.
- **Matched.** Shows the card title and ID, an **Approved by … · date** badge and the manual source (e.g. "Rev C · p.4", linked to the PDF page). It also shows what was understood (machine, alarm, symptoms). The operator corrects details by voice ("alarm 301") or by tapping the alarm.
- **Guided step.**
  - One step at a time, with large text, "Step N of M" and the step read aloud.
  - The operator answers by voice: "done / అయింది / हो गया", "repeat", or "didn't work".
  - Buttons stay as a backup.
  - **Hands-free:** after each step is read, the mic opens for 10 s.
- **Safety gate.** Amber, with a lock. It shows the exact phrase to say and "Enforced in code by plant rule SR-03, not by AI". "Yes", "next" and "ok" are refused.
- **Danger.** Red full screen: "Stop. Engineer notified." It shows the word that triggered it, and the remaining steps are skipped.
- **No card.** "No approved card for this fault. Sending to the engineer with your report." No free-form AI advice is ever shown.
- **Escalated.** Shows what the engineer received: the operator's words, the reason, and each step tried with its time. The step that failed and the gate confirmations are marked. The engineer's acknowledgement updates live.

## Safety and workflow rules (enforced in the backend, covered by tests)
- **Gates.** A gate opens only on its phrase. `POST /answer` with "yes", "next" or "ok" returns `gate_blocked`. Status can't be forced past the procedure.
- **Danger words** (smoke, fire, sparks, burning smell, injury; te/hi/en) skip all checks. The server re-checks the raw transcript too. Hindi "आग" (fire) is not triggered by "आगे" (ahead).
- **Roles.**
  - Only an operator reports and answers steps.
  - Only an engineer acknowledges and resolves.
  - Only a supervisor approves cards and uploads manuals.
  - Rejecting a card needs a reason.
- **One status function.** Every status change goes through one function, `transition()`, with an allowed-transitions table. It writes an audit row with a reason code, which the UI shows in the reader's language.
- **Draft cards.** A draft card is never used for guidance until it is approved. After approval it is preferred for the same fault, and it shows "Learned from INC-…".
- **Deterministic handover.** It is grouped into four sections: still open, resolved this shift, repeat faults and cards approved this shift. Every line links to a record. "Built from N saved records, no AI text."
- **Unsafe text is blocked.** A multilingual deny-list blocks unsafe engineer proposals and translations, such as "bypass" or "open the electrical panel".

## Seeded demo story
On first start (and after **Reset demo**) the fictional plant has:
- **INC-0004:** COMP-02 pressure drop, escalated a few minutes ago and waiting for the engineer.
- **INC-0003:** COMP-02 alarm 107, resolved. The engineer's fix is draft card **FC-FIX-001**, waiting for supervisor approval; the card page shows a diff against FC-COMP-107.
- **INC-0001 and INC-0002:** CNC-01 alarm 1050 twice in three days, a **repeat fault** on the dashboard.
- **A previous-shift handover** (Telugu), acknowledged by Lakshmi.
- **Dashboard tiles** computed from these records: median time to engineer acknowledgement, handover coverage, learned cards.

The 3-minute script is in **[DEMO_SCRIPT.md](DEMO_SCRIPT.md)**.

## Architecture
- **Backend:** Python, FastAPI, Pydantic, SQLite, PyMuPDF.
  - `services/language_service.py`: lexicon, alarm codes (incl. "two zero four" and Indic digits), danger words, yes/no/repeat, gate phrases.
  - `services/incident_service.py`: state machine with role rules, card matching, the guided procedure engine.
  - `services/card_service.py`: fix → draft → approve loop, with the related-card diff.
  - `services/handover_service.py`: grouped deterministic handover.
  - `services/retrieval_service.py`: BM25 search over PDF sections, current revision only.
  - `safety_service.py`, `providers.py`: optional Sarvam and LLM providers, with fallbacks.
- **Frontend:** React, Vite, Tailwind, lucide-react, and bundled Inter, Noto Sans Telugu and Noto Sans Devanagari fonts.
  - Every UI string is in `src/i18n/strings.js` in te / hi / en.
- **Deployment:** one Docker image; FastAPI serves the built frontend.

Main API: `GET /api/health` · `POST /api/demo/reset` · `POST /api/understand` · `POST/GET /api/incidents` · `POST /api/incidents/{id}/answer | escalate | engineer-acknowledgement | resolution` · `PATCH /api/incidents/{id}/status` · `GET /api/cards[/{id}]` · `POST /api/cards/{id}/review` · `POST /api/handovers/generate` · `POST /api/handovers/{id}/acknowledge` · `GET /api/dashboard/summary` · `GET/POST /api/documents[/upload]` · `GET /api/sop/search` · `POST /api/voice/transcribe | tts`

Write calls send `X-Actor-Name` and `X-Actor-Role` from the demo user switcher. **This is demo switching, not sign-in**; the server still enforces every role rule.

## What is mocked or incomplete (honest list)
- **Demo identity.** The user switcher is not authentication.
- **Fictional data.** Manuals and plant data are invented.
- **Translations.** Telugu and Hindi UI text, card steps and messages were written for the demo and are marked `TODO native review`. A learned card's new steps stay in the engineer's language until the supervisor adds translations; the operator screen says so.
- **Speech.**
  - Browser recognition needs Chrome or Edge, and an internet connection, because Chrome sends audio to Google.
  - Telugu voices for text-to-speech are not installed on every device; the text stays on screen.
- **Understanding.** A curated lexicon, not a model. Phrasing outside it leads to a clarification question.
- **Machine drawings.** Two hand-drawn SVG illustrations of the fictional demo machines, not CAD models of a real product. Part tags exist on the seeded cards; a step without a tag simply shows no highlight. If you ran an older copy under Docker, use **System → Reset demo data** once so the seeded cards get their part tags.
- **Learned cards.** A learned card replaces the manual card for that alarm, and the supervisor sees the full diff before approving.
- **Sarvam and LLM** integrations follow the current Sarvam API docs but were **not tested with real keys**.
- **Not built.** CMMS/MES integration, sensors, notifications, real sign-in.
- **Docker.** `docker compose` could not be run in the build environment (no Docker daemon there). Each Dockerfile step was verified natively:
  - a clean frontend build;
  - the Python install;
  - an app start from an empty data folder.

## Code size
About 5,600 lines of original code: backend ~2,400, frontend ~2,800, tests ~400.
