# MachineMitra: 3-minute demo script

Follows the seeded demo data. Everything shown is real app behaviour; nothing is faked.

## Before you record

Get the app ready:
- Start the app (`docker compose up --build`) and open `http://localhost:8000` in **Chrome or Edge**.
- Allow the microphone.
- Open **System → Reset demo data → Reset now** so the incident IDs below match. Your first new incident will be **INC-0005**.
- Click **Demo walkthrough** in the header. The tracker (bottom-left) switches user and screen at each step; press **Next** on it between scenes. Tap its **(i)** for a one-line hint, or minimise it while recording.

Set up the recording:
- Record at 1280×800 or larger, with system audio on so the read-aloud steps are heard.
- If your device has no Telugu voice, the steps still appear on screen; say so in the voice-over.
- **Backup for every spoken line:** if speech recognition mishears, use the on-screen buttons. For the very first report, use **type instead**. The record will say "typed", honestly.

---

## 0:00 – 0:15 · The problem (How it works page)

**Show:** the landing page. Point at the three "why voice" tiles, then the 7-step loop.

**Say:** "Lakshmi runs a CNC machine in a small factory. Her hands are gloved and oily, she thinks in Telugu, and the manual is in English. When an alarm comes, she waits for an engineer. MachineMitra lets her speak the fault and follow the plant's approved fix, safely."

**Click:** *Start the 3-minute demo* (tracker 1/8). You are now Lakshmi on the operator screen, in Telugu.

## 0:15 – 0:35 · 1/8 Operator speaks a fault

**Show:** CNC-01 selected, the big mic.

**Do:** tap the mic and say:

> **ఈ CNC machine ఆగిపోయింది, display లో alarm 204 వస్తోంది**

**Point at:** the live transcript and the **Mixed** language pill.

## 0:35 – 0:55 · 2/8 Approved card matched

**Show:** the green **Matched** panel:
- *Alarm 204 – Spindle motor overload*
- **FC-CNC-204**
- **Approved by Anita Sharma**
- source **CNC-01 Manual Rev C · p.4** (click it once; the PDF opens at page 4, then close it)
- the understood chips: CNC-01, the red **ALM 204** display, machine stopped
- the machine drawing with the first step's part (control panel) pulsing, and the step dots (eye, lock, eye…)

**Say:** "It never makes up a fix. It found the card our supervisor approved, with the manual page."

**Do:** the mic re-opens by itself; say **అవును** (or tap *Start guided steps*).

## 0:55 – 1:25 · 3/8 Safety gate

**Do:**
1. **Step 1** is read aloud; the drawing points at the control panel ("Look here"). Say **అయింది** (or tap the big ✓).
2. **Step 2** is the amber **Safety gate**: hazard stripes, the blue "isolate" sign, the stack light turns amber and the main isolator switch pulses on the drawing. "Enforced in code by plant rule SR-03, not by AI".
3. Say **అవును**. The gate is **refused**: "This is a safety step… say 'పవర్ ఆఫ్'".
4. Say **పవర్ ఆఫ్**. The gate opens.

**Say:** "Yes won't open it. Only the exact phrase, checked in code."

## 1:25 – 1:45 · 4/8 Didn't work → escalate

**Do:** steps 3–5 say **అవును / అయింది**. These are hands-free: the mic opens after each step is read.

**At step 6, say:**

> **లేదు, ఇంకా శబ్దం వస్తోంది**

**Show:** the red **Sent to the engineer** panel:
- INC-0005
- *Your words*
- *Why*: fault still there after all steps
- each step tried with its time, the gate confirmation, and "failed here"
- the amber "Waiting for the engineer to acknowledge…" line, which updates live

## 1:45 – 2:15 · 5/8 Engineer acknowledges and resolves

(The tracker switches to Ravi Kumar → Incident queue, in English.)

**Show:**
- INC-0005 at the top under **Waiting for you**, with the full timeline: report → card matched → each answer → gate confirmed → escalated.
- INC-0004 is also waiting; it was seeded.

**Do:**
1. Click **Acknowledge**. Optional: switch to Lakshmi for a second to show the operator panel now says "Ravi Kumar acknowledged at …".
2. Fill in the fix:
   - Root cause: `Chip conveyor jammed; chips packed around the spindle coolant nozzle`
   - Fix done: `Cleared the conveyor jam and cleaned the coolant nozzle`
3. Tick **Propose as new fault card**. After typing the steps (next item), set **Where on the machine?** to **Chip conveyor** for both lines; the small drawing shows it.
4. Enter the operator steps, one per line:
   ```
   Look at the chip conveyor exit. Is it running and free of chip jams?
   Using the chip hook only, clear chips at the conveyor inlet. Done?
   ```
5. Click **Mark resolved and send draft card for approval**. The screen shows "Draft card FC-FIX-002 is waiting for supervisor approval."

## 2:15 – 2:35 · 6/8 Supervisor approves the learned card

(The tracker switches to Anita Sharma → Fault cards.)

**Show:** **Cards awaiting approval (2)**. On FC-FIX-002, point at:
- *Learned from incident INC-0005*, proposed by Ravi Kumar;
- the SR-03 gate;
- the green **+ new** steps next to the current card FC-CNC-204.

**Do (optional):** open *steps still need Telugu / Hindi text* and paste the Telugu lines:
```
చిప్ కన్వేయర్ బయటి వైపు చూడండి. అది నడుస్తూ, చిప్స్ జామ్ లేకుండా ఉందా?
చిప్ హుక్‌తో మాత్రమే కన్వేయర్ ఇన్‌లెట్ దగ్గర చిప్స్ తీసేయండి. అయిందా?
```

**Do:** type the note `Checked on the floor with Ravi`, then click **Approve for operators**. It moves to *Approved cards* with **Learned from INC-0005**.

**Optional:** the Dashboard now shows **Learned cards 1**.

## 2:35 – 2:48 · 7/8 Same fault, guided by the learned card

(The tracker switches to Lakshmi → Report a fault.)

**Do:** say the same sentence again: **ఈ CNC machine ఆగిపోయింది, display లో alarm 204 వస్తోంది**

**Show:** the Matched panel shows **FC-FIX-002**, **Learned from INC-0005**, **Approved by Anita Sharma**, and the repeat-fault note. Optional: start the steps; after the gate, steps 2 and 3 point at the **chip conveyor** on the drawing.

**Say:** "Yesterday's fix is today's procedure, only after the supervisor approved it."

## 2:48 – 3:00 · 8/8 Handover in Telugu

(The tracker switches to Lakshmi → Shift handover.)

**Do:** with the handover language set to **తెలుగు**, click **హ్యాండోవర్ తయారు చేయండి**.

**Show:** the four sections:
- still open;
- resolved this shift (INC-0005, with Ravi's fix);
- repeat faults (alarm 1050 ×2, alarm 204 ×2);
- cards approved this shift (FC-FIX-002).

Tap **INC-0005** to show the full record. Press **చదివి వినిపించు** (read aloud). Point at the footer: **"N సేవ్ చేసిన రికార్డుల నుండి తయారైంది, AI రాసిన వాక్యాలు లేవు."** ("Built from N saved records, no AI text.")

**Close:** "Approved cards only, safety in code, a full record, and a plant that learns from every fix. MachineMitra."

---

### If you have 10 extra seconds: the danger stop
As Lakshmi, report: **మోటార్ దగ్గర పొగ వస్తోంది** ("smoke near the motor"). The red **Stop. Engineer notified.** screen appears, shows the trigger word **పొగ**, and no checks are given.
