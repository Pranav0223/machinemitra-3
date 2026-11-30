"""Generate the FICTIONAL sample manuals used by the demo.

These are not real instructions for any real machine. Every page says so.
Run: python scripts/make_sample_pdfs.py
"""
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent.parent / "data" / "docs"
BANNER = "FICTIONAL DEMO DOCUMENT - Bharat Precision Components (DEMO) - not for use on real machinery"

CNC_REV_C = [
    ("BPC-VM400 Vertical Machining Centre (CNC-01)\nOperator & Maintenance Manual - Revision C\n\n"
     "Machine ID: CNC-01. Location: Line 1, Bay 2.\n"
     "This revision supersedes Revision B. Alarm 204 restart procedure changed in Section 3.4."),
    ("1 Safety Rules\n"
     "1.1 Never bypass, tape, or disable the door interlock or any safety guard.\n"
     "1.2 Only authorised maintenance engineers may open electrical panels or spindle covers.\n"
     "1.3 Operators isolate power only using the main isolator switch on the front of the machine.\n"
     "1.4 In case of smoke, burning smell, sparks or injury: press EMERGENCY STOP, move away, "
     "and inform the shift supervisor and maintenance immediately. Do not attempt checks."),
    ("2 Alarm Codes\n"
     "2.1 Alarm 204 - Spindle motor overload. Possible tool jam, chip build-up, or bearing wear.\n"
     "2.2 Alarm 301 - Door interlock open. Door not fully closed or latch misaligned.\n"
     "2.3 Alarm 1050 - Coolant level low. Coolant tank below MIN line.\n"
     "2.4 Alarm 520 - Servo axis overload. Engineer only. No operator procedure."),
    ("3 Operator Checks - Alarm 204 Spindle Motor Overload\n"
     "3.1 Press FEED HOLD and wait until the spindle stops completely.\n"
     "3.2 Switch the main isolator OFF before any visual check.\n"
     "3.3 Through the closed door window, confirm the spindle area is clear of broken tools and heavy chip build-up. "
     "Do not open any cover.\n"
     "3.4 Check the coolant sight glass on the left side; level must be above MIN.\n"
     "3.5 Switch the isolator ON and press RESET once. Do not press RESET repeatedly.\n"
     "3.6 Run the spindle at low speed. If the alarm or unusual sound returns, stop and escalate to maintenance."),
    ("4 Operator Checks - Alarms 301 and 1050\n"
     "4.1 Alarm 301: close the door fully and check the latch is engaged. Never bypass the interlock. "
     "If the alarm remains with the door closed, escalate.\n"
     "4.2 Alarm 1050: switch the isolator OFF, top up coolant using approved mix CL-5 from the store up to the MAX line, "
     "switch ON and press RESET once."),
    ("5 Escalation\n"
     "5.1 Escalate to maintenance when a check fails, when a fault is not listed, or when an alarm returns after reset.\n"
     "5.2 Record the alarm code, symptoms, and the checks already performed."),
]

CNC_REV_B = [
    ("BPC-VM400 Vertical Machining Centre (CNC-01)\nOperator Manual - Revision B (SUPERSEDED by Revision C)"),
    ("3 Operator Checks - Alarm 204\n"
     "3.1 Press RESET and restart the spindle at full speed to clear the overload.\n"
     "(Superseded: Revision C requires isolation and visual checks first.)"),
]

COMP_REV_A = [
    ("BPC-AC22 Screw Air Compressor (COMP-02)\nOperator Manual - Revision A\n\n"
     "Machine ID: COMP-02. Location: Utility Room 1."),
    ("1 Safety Rules\n"
     "1.1 Never open the compressor enclosure while running or pressurised.\n"
     "1.2 Never touch pressurised hoses or fittings to look for leaks.\n"
     "1.3 Only maintenance engineers may release system pressure or open the enclosure."),
    ("2 Fault Codes\n"
     "2.1 Alarm 107 - High discharge temperature.\n"
     "2.2 Pressure drop - line pressure below 6 bar, no alarm code."),
    ("3 Operator Checks - Pressure Drop\n"
     "3.1 Check the auto-drain valve under the receiver tank is closed.\n"
     "3.2 Standing at least 1 metre away, listen for hissing at visible hose joints. Do not touch pressurised lines.\n"
     "3.3 Check the line pressure gauge. Normal range is 6 to 8 bar. If below 6 bar after checks, escalate."),
    ("4 Operator Checks - Alarm 107 High Temperature\n"
     "4.1 Press STOP. Do not open the enclosure.\n"
     "4.2 Look at the cooler air inlet grille; it must be free of dust or blockage. Do not open panels.\n"
     "4.3 Wait 15 minutes and restart. If alarm 107 returns, escalate."),
]


def write_pdf(path: Path, pages: list[str]) -> None:
    doc = pymupdf.open()
    for i, text in enumerate(pages, 1):
        page = doc.new_page(width=595, height=842)
        page.insert_text((40, 30), BANNER, fontsize=8, color=(0.7, 0, 0))
        page.insert_textbox(pymupdf.Rect(50, 60, 545, 800), text, fontsize=12, fontname="helv")
        page.insert_text((280, 820), f"Page {i}", fontsize=8)
    doc.save(path)


def main(out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    write_pdf(out / "CNC-01_manual_revC.pdf", CNC_REV_C)
    write_pdf(out / "CNC-01_manual_revB.pdf", CNC_REV_B)
    write_pdf(out / "COMP-02_manual_revA.pdf", COMP_REV_A)
    print("Sample PDFs written to", out)


if __name__ == "__main__":
    main()
