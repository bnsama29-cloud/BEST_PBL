"""Build the BEST Topic 8C PBL report on the III-Sem EEE/ECE PBL template (cover, certificate,
contents page and rubric page kept as in the template).

From E:\\PBL\\BEST:
    py -3.14 report/make_figures.py      # figures in report/figs
    py -3.14 report/build_report.py      # writes presentation docs/BEST_PBL_Report_Topic8C.docx
Then update the TOC and export the PDF with AMC/report/finalize_word.ps1 -Doc ... -Pdf ...
"""
import copy
import json
import re
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


HERE = Path(__file__).parent
BEST = HERE.parent
TEMPLATE = BEST / "III_Sem_EEE_ECE_PBL_Report_Template and Rubrics.docx"
OUT = BEST / "presentation docs" / "BEST_PBL_Report_Topic8C.docx"
OUT.parent.mkdir(exist_ok=True)
FIGS = HERE / "figs"
FONT = "Bookman Old Style"

TITLE = "Virtual Solar Irradiance and PV Temperature Monitoring System to Evaluate Solar Panel Performance"
TEAM = [("Samarth BN", "1RV25EC174"), ("Samarth S Sastry", "1RV25EC176"),
        ("Samrudh S Malali", "1RV25EC178"), ("Sathvik S Kubakaddi", "1RV25EC185")]
GUIDE = "Dr. Veena Divya K"
COURSE = "FOUNDATIONS OF ENGINEERING MEASUREMENTS AND SAFETY (EE236AI)"

d = docx.Document(TEMPLATE)
P = d.paragraphs


def set_runs(p, texts):
    """Replace a paragraph's text, keeping the first run's formatting for each new run."""
    runs = p.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    runs[0].text = texts


# ── Cover page ───────────────────────────────────────────────────────────────
r4 = P[4].runs
r4[1].text = "“" + TITLE + "”"
r4[2].text = ""
r4[3].text = ""
r5 = P[5].runs
for i, (n, u) in enumerate(TEAM):
    r5[3 + i].text = ("" if i == 0 else "\n") + f"{n} – {u}"
r5[7].text = f"\n\nUnder the guidance of\n{GUIDE}\n"
r7 = P[7].runs
r7[0].text, r7[1].text, r7[2].text = COURSE, "", ""

# ── Certificate ──────────────────────────────────────────────────────────────
names = ", ".join(f"{n} ({u})" for n, u in TEAM[:-1]) + f" and {TEAM[-1][0]} ({TEAM[-1][1]})"
r21 = P[21].runs
r21[1].text = (f"This is to certify that Mr. {names} have satisfactorily completed the ")
r21[3].text = f" of {COURSE} prescribed by the department during the year 202"
# Staff in-charge numbered lines
P[30].runs[0].text = GUIDE
# four names make the certificate one line longer: drop two empty spacer lines so it stays on one page
if len(TEAM) > 3:
    for k in (22, 23):
        if not P[k].text.strip() and not P[k]._p.xpath(".//w:drawing|.//w:pict"):
            P[k]._p.getparent().remove(P[k]._p)

# ── Contents page replaces the "REPORT STRUCTURE" guidance table ──────────────
heading_p = P[32]
heading_p.runs[1].text = "T"
heading_p.runs[2].text = "ABLE OF CONTENTS"
for r in heading_p.runs[1:]:
    r.bold = True
    r.font.size = Pt(14)
heading_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
guide_tbl = d.tables[0]
anchor = P[35]._p          # paragraph holding the page break before the rubric page
body_items = []            # (element) inserted before anchor in order


def place(el):
    anchor.addprevious(el)
    return el


def para(text="", size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         style=None, space_after=6, line=1.5, color=None, keep=False):
    p = d.add_paragraph(style=style)
    place(p._p)
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if keep:
        pf.keep_with_next = True
    parts = text if isinstance(text, list) else [text]
    for part in parts:
        if isinstance(part, tuple):
            t, fmt = part
        else:
            t, fmt = part, {}
        r = p.add_run(t)
        r.font.name = FONT
        r._r.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        r.font.size = Pt(fmt.get("size", size))
        r.bold = fmt.get("bold", bold)
        r.italic = fmt.get("italic", italic)
        if fmt.get("sub"):
            r.font.subscript = True
        if color or fmt.get("color"):
            r.font.color.rgb = RGBColor.from_string(fmt.get("color", color))
    return p


def page_break():
    p = d.add_paragraph()
    place(p._p)
    p.add_run().add_break(WD_BREAK.PAGE)


def heading(text, level=1):
    p = para(text, size=14 if level == 1 else 12.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
             style=f"Heading {level}", space_after=8, line=1.15, color="000000", keep=True)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    return p


def bullets(items, size=12):
    for it in items:
        p = para(it, size=size, style="List Bullet", space_after=3, line=1.3)
        p.paragraph_format.left_indent = Inches(0.35)


FIG_N = [0]
TAB_N = [0]


def figure(path, caption, width=6.3):
    p = d.add_paragraph()
    place(p._p)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    FIG_N[0] += 1
    para(f"Figure {FIG_N[0]}: {caption}", size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=10, line=1.15)


def set_cell_border(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "000000")
        borders.append(e)
    tcPr.append(borders)


def shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), hex_)
    tcPr.append(s)


def table(rows, widths, caption, size=10.5, head_fill="DBE5F1"):
    TAB_N[0] += 1
    para(f"Table {TAB_N[0]}: {caption}", size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=4, line=1.15, keep=True)
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    place(t._tbl)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            set_cell_border(c)
            if i == 0:
                shade(c, head_fill)
            cp = c.paragraphs[0]
            cp.paragraph_format.space_after = Pt(1)
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 or len(str(val)) > 18 else WD_ALIGN_PARAGRAPH.CENTER
            r = cp.add_run(str(val))
            r.font.name = FONT
            r.font.size = Pt(size)
            r.bold = i == 0
            if i < len(rows) - 1:
                cp.paragraph_format.keep_with_next = True   # keep the table on one page
        trPr = t.rows[i]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
    para("", space_after=4, line=1.0)
    return t


def equation(text):
    para([(text, {"italic": True})], align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4, line=1.3)


def toc_field(p):
    """Insert a TOC field (headings 1-2); Word fills it when the document is updated."""
    r = p.add_run()
    fb = OxmlElement("w:fldChar"); fb.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = 'TOC \\o "1-2" \\h \\z \\u'
    fs = OxmlElement("w:fldChar"); fs.set(qn("w:fldCharType"), "separate")
    tx = OxmlElement("w:t"); tx.text = "Right-click and choose Update Field to build the table of contents."
    fe = OxmlElement("w:fldChar"); fe.set(qn("w:fldCharType"), "end")
    for el in (fb, it, fs, tx, fe):
        r._r.append(el)


# Contents: replace guidance table with a TOC field
toc_p = d.add_paragraph()
guide_tbl._tbl.addprevious(toc_p._p)
toc_field(toc_p)
guide_tbl._tbl.getparent().remove(guide_tbl._tbl)

# ══ REPORT BODY (sensors-only design, 2026-12-10) ═══════════════════════════
CFG = json.loads((BEST / "config.json").read_text())


def code_block(path, size=8.5):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        p = para(line if line else " ", size=size, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=0, line=1.0)
        for r in p.runs:
            r.font.name = "Courier New"


heading("ABSTRACT")
para("Small photovoltaic (PV) installations are rarely monitored, because a pyranometer and a "
     "calibrated logger cost more than the panel itself. This project designs a very low-cost, "
     "offline-first condition monitor around an Arduino Uno/Nano, two sensors and two resistors. "
     "The circuit is designed for a nominal 10 kΩ NTC thermistor in a 10 kΩ divider and a GL5539 "
     "LDR in a 10 kΩ divider for an uncalibrated light-level proxy. The physical temperature sensor "
     "has not yet been verified; the pictured 10D-9 part appears to be a 10 Ω inrush limiter and is "
     "not suitable as the sensing thermistor. "
     "The firmware averages eight ADC readings of each input and sends one JSON line per second over USB. "
     "A Python program converts the readings, estimates the expected cell temperature and the power of a "
     "6 V, 1 W reference panel with the NOCT model, draws illustrative I–V and P–V curves, and flags a "
     "persistent difference between measured and modelled temperature with a hysteresis detector (trip "
     "at 12 °C for three samples, clear below 7 °C for three samples). A separate provisional over-temperature "
     "rule trips at 60 °C and clears at 55 °C after three consecutive samples in each band. A Streamlit dashboard shows every "
     "value and states which values are measured and which are estimated. The beta coefficient and alert limits "
     "must be confirmed from the physical sensor calibration and panel datasheet.")
para("Software checks include automated Python unit tests and an Arduino Uno firmware compile. "
     "Calculated NTC codes for the 10-bit Arduino ADC are near 512 at 25 °C, 403 at 35 °C, and 204 "
     "at 60 °C. These are design values, not measurements. A 360-sample offline simulation and a "
     "software fault-injection test exercise the detector. An archived ESP32/Wokwi simulation is "
     "retained only as backup software history and does not validate the Arduino hardware. No physical "
     "measurements are available yet; all generated results are simulations, not experimental data.")
para([("Keywords: ", {"bold": True}), "photovoltaic monitoring, Arduino Uno, NTC thermistor, voltage divider, "
      "NOCT model, measurement uncertainty, hysteresis detector"])

# 1 ─ Introduction
page_break()
heading("1. INTRODUCTION")
heading("1.1 Background", 2)
para("The output of a PV module depends mainly on two quantities: the solar irradiance on its surface "
     "and the temperature of its cells. Output power rises almost linearly with irradiance but falls by "
     "about 0.4 % for every degree Celsius rise in cell temperature for crystalline silicon. On a clear "
     "day a module can run 25–30 °C above ambient, so a hot module produces noticeably less power than "
     "its nameplate rating. A module that runs much hotter than expected for the present light and "
     "ambient conditions may have a fault such as a shaded or cracked cell, a failed bypass diode or "
     "poor ventilation.")
para("Large solar plants detect such faults with pyranometers, reference cells, string current sensors "
     "and SCADA systems. Rooftop and laboratory panels usually have none of these. This project asks how "
     "much useful condition information can be obtained from a microcontroller, a thermistor and a "
     "photoresistor alone, and how the limits of such a low-cost system should be stated honestly.")
heading("1.2 Relevance to engineering measurements", 2)
para("The project applies the topics of Foundations of Engineering Measurements and Safety: transducer "
     "selection and characterisation (thermistor, photoresistor), signal conditioning with resistive "
     "dividers, analog-to-digital conversion and averaging, calibration against a reference thermometer "
     "(the method of BEST Exp 9), sensor self-heating, the difference between a measured quantity and an estimated one, and "
     "the propagation of component tolerances into the result.")
heading("1.3 Literature survey", 2)
table([["Source", "Key point", "Use in this project"],
       ["Skoplaki and Palyvos (2009) [1]", "Review of cell-temperature models; NOCT model "
        "T_c = T_a + (NOCT − 20)·G/800 is the most common simple form", "Cell temperature estimate"],
       ["Duffie and Beckman [2]", "PV performance, temperature coefficients, I–V curve shape",
        "Power derating −0.4 %/°C; curve form"],
       ["Steinhart and Hart (1968) [3]; thermistor β model", "Resistance–temperature relation of NTC thermistors",
        "β-model conversion; calibration fits R25 and β"],
       ["Microchip ATmega328P / Arduino documentation [4]", "10-bit ADC and analog input range",
        "A0/A1 input and ADC conversion"],
       ["IEC 61215 / IEC 61853 [5]", "Standard test conditions (1000 W/m², 25 °C) and NOCT conditions "
        "(800 W/m², 20 °C, 1 m/s)", "Reference conditions for the model"],
       ["RVCE BEST laboratory manual [6]", "Thermistor characterisation (Exp 9), use of DMM",
        "Sensor calibration procedure"]],
      [1.8, 2.6, 1.9], "Literature and reference sources")

# 2 ─ Problem statement and objectives
heading("2. PROBLEM STATEMENT AND OBJECTIVES")
heading("2.1 Problem statement", 2)
para("Design a low-cost monitor that measures the temperature of a PV module and a light-level proxy, "
     "compares the measured temperature with the temperature expected from a standard model, and warns "
     "when the two disagree persistently. The system must use as few parts as possible, mostly from "
     "laboratory stock, must state clearly which values are measured and which are estimated, and must be "
     "verifiable without hardware before the bench build.")
heading("2.2 Objectives", 2)
bullets(["Design the two sensor dividers for Arduino Uno/Nano A0 and A1, within the 0–5 V input range.",
         "Write firmware that samples both inputs once per second and sends JSON lines over USB.",
         "Implement in Python the sensor conversions, the NOCT temperature and power model, illustrative "
         "I–V and P–V curves and a hysteresis residual detector.",
         "Build a Streamlit dashboard and an offline simulator that produces the same packet format "
         "without hardware.",
         "Verify the software with unit tests, an Arduino firmware compile and a software fault-injection test. "
         "Treat archived ESP32/Wokwi output as backup-only.",
         "Prepare a bench validation and calibration procedure, an error budget and a safety note for the "
         "hardware stage."])
heading("2.3 Scope", 2)
para("The LDR gives a trend proxy only; it is not a calibrated irradiance sensor. PV power and the I–V "
     "curves are model estimates for a 6 V, 1 W reference panel; no electrical quantity is measured. "
     "An earlier version also measured panel voltage across a 47 Ω load; it was removed to simplify the "
     "build (Section 3.4). Accuracy claims for the hardware are deferred until the procedure of "
     "Section 5.5 has been carried out.")

# 3 ─ Methodology
heading("3. METHODOLOGY")
heading("3.1 Steps adopted", 2)
bullets(["Requirements: fewest parts, lab stock where possible, inputs within 0–5 V.",
         "Sensor design: divider orientation, fixed resistor value, 10-bit ADC code range.",
         "Model design: NOCT cell temperature, linear power derating, voltage and current temperature "
         "coefficients, normalised curve shape.",
         "Firmware: sampling, 8-sample averaging, JSON-lines output.",
         "Python software: packet validation, conversions, model, detector, dashboard, simulator.",
         "Verification: unit tests, Arduino compile check, offline simulation, fault injection.",
         "Preparation of the bench calibration procedure, error budget and safety note."])
heading("3.2 Components", 2)
table([["Qty", "Item", "Purpose"],
       ["1", "Arduino Uno/Nano (ATmega328P) + USB data cable", "A0/A1 analog inputs, USB serial"],
       ["1", "NTC thermistor, nominal 10 kΩ; beta to confirm", "Module temperature"],
       ["1", "GL5539 LDR (5 mm photoresistor)", "Light-level proxy"],
       ["1", "10 kΩ ¼ W resistor", "Fixed leg of the NTC divider"],
       ["1", "10 kΩ ¼ W resistor", "Fixed leg of the LDR divider"],
       ["1", "100 nF ceramic capacitor", "Holds the NTC node during ADC sampling"],
       ["1", "Breadboard, 6 jumper wires", "Assembly"],
       ["opt.", "Digital multimeter, thermometer", "Check resistors; calibrate the NTC"]],
      [0.6, 3.4, 2.5], "Planned bill of materials; verify parts and costs")
heading("3.3 Software tools", 2)
table([["Tool", "Use"],
       ["Arduino IDE / arduino-cli (Arduino AVR core)", "Firmware build for Uno/Nano"],
       ["Python 3, unittest", "Conversions, model, detectors, recorder, simulator; automated unit tests"],
       ["Streamlit", "Dashboard (simulator or serial mode)"],
       ["Wokwi ESP32 backup simulator", "Historical simulation only; not an Arduino test"],
       ["matplotlib, pandas", "Figures and analysis of the simulation log"]],
      [3.0, 3.3], "Software tools")
heading("3.4 Design decisions", 2)
bullets(["A0 reads the NTC and A1 reads the LDR on the Uno/Nano 10-bit ADC.",
         "Both sensors use the same circuit: a fixed resistor to 5 V and the sensor to ground. For the "
         "NTC the fixed resistor equals the nominal R₂₅ (10 kΩ), so the node sits near mid-scale (2.5 V) at 25 °C. "
         "The 3950 K beta value is provisional until the physical part is identified or calibrated. A 100 nF "
         "capacitor on this node helps stabilize the ADC input; the node's source resistance is about 5 kΩ at 25 °C.",
         "For the GL5539 LDR a 10 kΩ fixed resistor spreads the codes over roughly 10–10 000 lux; a larger "
         "resistor would saturate the input in sunlight.",
         "The readings are ratiometric to the 5 V rail, so raw codes are sent; the conversion needs only "
         "the code and the fixed resistor value.",
         "Sensors-only simplification: the panel-voltage divider, filter capacitor, 47 Ω load and the PV "
         "panel of the first design were removed. This cut the parts list to two sensors, two resistors and a capacitor "
         "and removed all work with an energy source, at the cost of no longer measuring panel power.",
         "Each code is the average of eight readings, which reduces ADC noise without slowing the 1 Hz output."])

# 4 ─ System design
heading("4. SYSTEM DESIGN")
heading("4.1 Block diagram", 2)
para("Figure 1 shows the system. The two sensor dividers feed A0 and A1 of the Arduino Uno/Nano. The "
     "board sends one JSON packet per second over USB to a PC. The Python program validates each packet, converts it, "
     "runs the model and both detectors, and updates the dashboard and a CSV log. The offline simulator "
     "produces packets in the same format, so the whole software chain can be run without hardware.")
figure(FIGS / "fig_block.png", "Block diagram of the PV monitoring system", width=6.4)
heading("4.2 Flowchart", 2)
figure(FIGS / "fig_flowchart.png", "Flowchart: Arduino firmware (left) and per-packet Python processing (right)",
       width=6.0)
heading("4.3 Circuit diagram", 2)
figure(FIGS / "fig_circuit.png", "Circuit diagram: NTC and LDR dividers on Arduino Uno/Nano", width=4.6)
table([["Pin", "Signal", "Circuit"],
       ["A0", "NTC", "5 V – 10 kΩ – node – NTC – GND; 100 nF node–GND"],
       ["A1", "LDR", "5 V – 10 kΩ – node – LDR – GND"],
       ["USB", "Serial", "JSON lines, 9600 baud, 1 Hz"]],
      [1.7, 1.3, 3.3], "Arduino Uno/Nano pin allocation")
heading("4.4 Working principle", 2)
para([("Module temperature. ", {"bold": True}),
      "The NTC is the lower leg of a divider fed from 5 V, so its resistance follows from the 10-bit ADC code "
      "N (0–1023) and fixed resistor R_f; temperature follows from the β model:"])
equation("R_NTC = R_f · N / (1023 − N)        1/T = 1/T₂₅ + (1/β)·ln(R_NTC / R₂₅)")
para("With nominal R₂₅ = R_f = 10 kΩ and provisional β = 3950 K, the ideal code is near 512 at 25 °C, "
     "403 at 35 °C and 204 at 60 °C "
     "(Figure 4, left). These are calculated values, not measurements. Codes at either end of the range are reported as saturated, not as a temperature.")
para([("Light proxy. ", {"bold": True}),
      "Bright light lowers the LDR resistance and therefore the code. The code is mapped linearly between a "
      "configured dark code (975) and bright code (125) onto 0–1100 W/m² and clamped (Figure 4, right). This proxy "
      "indicates trends only; an LDR is nonlinear, spectrally different from silicon and not calibrated."])
para([("Model. ", {"bold": True}),
      "The expected cell temperature and power come from the NOCT model with the reference-panel "
      "parameters of Table 5:"])
equation("T_cell = T_amb + (NOCT − 20) · G / 800        P_est = P_STC · (G/1000) · [1 + γ (T_cell − 25)]")
para("The temperature-only efficiency result is relative to the STC value, not absolute module efficiency: "
     "η_rel = 100 · max(0, 1 + γ (T_cell − 25)) %. Absolute efficiency needs verified nameplate efficiency "
     "or module area, which has not been supplied.")
para("The difference r = T_module − T_cell is the residual. A sensor on the back of a module normally "
     "reads a few degrees below the cell; a large residual that persists suggests a hot spot or poor "
     "cooling (positive r) or a sensor that has come off the panel (negative r). The detector trips when "
     "|r| ≥ 12 °C for three consecutive samples and clears when |r| ≤ 7 °C for three consecutive "
     "samples, so noise near a single threshold cannot make it toggle.")
para("The separate over-temperature alert uses the measured module temperature: it trips at or above 60 °C "
     "for three consecutive samples and clears at or below 55 °C for three samples. These thresholds are "
     "provisional until checked against the selected panel datasheet; they are not a validated safety limit.")
figure(FIGS / "fig_sensors.png", "Calculated Arduino ADC transfer curves: NTC temperature (left) and LDR proxy "
       "using provisional mapping endpoints (right)", width=6.4)
heading("4.5 Design calculations", 2)
pv = CFG["pv_module"]
table([["Parameter", "Value", "Basis"],
       ["Reference panel P_STC / V_oc / I_sc", f"{pv['p_stc_w']} W / {pv['voc_stc_v']} V / {pv['isc_stc_a']} A", "config.json"],
       ["NOCT", f"{pv['noct_c']} °C", "provisional; verify selected panel datasheet"],
       ["γ (power), α (I_sc), β (V_oc)", "−0.4 %/°C, +0.05 %/°C, −0.3 %/°C", "provisional model defaults"],
       ["NTC node at 25 °C", "2.50 V (code 512)", "equal nominal 10 kΩ legs"],
       ["NTC node 0–100 °C", "3.85–0.33 V (codes ≈788–67)", "β model"],
       ["NTC self-heating at 25 °C", "0.625 mW", "(250 µA)² × 10 kΩ"],
       ["Divider current at 25 °C", "250 µA", "5 V / 20 kΩ"],
       ["Sensitivity near 25 °C", "≈ 11 codes/°C", "slope of Figure 4"],
       ["Code resolution near 25 °C", "≈ 0.09 °C", "1 code ÷ 11 codes/°C"],
       ["Code noise after averaging 8", "÷ √8 ≈ 2.8", "independent samples"]],
      [2.2, 2.0, 2.1], "Design values and calculations")
heading("4.6 Safety", 2)
bullets(["The circuit runs from the Arduino's regulated 5 V rail over USB. Both ADC nodes stay between 0 and "
         "5 V by construction; do not connect panel voltage to the analog pins.",
         "No panel, battery or bench supply is connected to the circuit; there is no energy source that "
         "could drive a large fault current.",
         "Wiring is changed only with USB unplugged.",
         "During calibration in water the probe is kept in a sealed bag; the Arduino and breadboard stay dry.",
         "The system only measures and displays. It does not switch any equipment."])

# 5 ─ Implementation
heading("5. IMPLEMENTATION")
heading("5.1 Firmware", 2)
para("The sketch (`hardware/firmware/arduino_uno_topic8c`) samples A0 and A1, averages eight 10-bit "
     "readings, and prints one JSON line every 1000 ms at 9600 baud, for example:")
equation('{"ts_ms": 12000, "ntc_adc": 512, "ldr_adc": 300}')
para("The primary firmware is compiled for `arduino:avr:uno`. The archived ESP32 sketch is retained "
     "separately as backup and is not used by the Arduino build.")
heading("5.2 Python software", 2)
table([["Module", "Function"],
       ["sensors.py", "NTC code → resistance → °C (β model), saturation flags; LDR code → bounded proxy"],
       ["ingestion.py", "Parse and validate JSON lines; conversions, model and detector per packet"],
       ["pv_model.py", "NOCT cell temperature, P_est, V_oc, I_sc; normalised I–V / P–V curves"],
       ["anomaly.py", "Hysteresis residual detector (trip/clear thresholds and sample counts)"],
       ["simulator.py", "Deterministic daylight cycle in the same packet format"],
       ["dashboard.py", "Streamlit: simulator or serial source, metrics, plots, CSV log"]],
      [1.4, 4.9], "Python modules (best_topic8c)")
heading("5.3 Configuration", 2)
para("All calibration constants are kept in config.json, so the values found on the bench (R25 and β from "
     "the calibration, the measured fixed resistors, the LDR dark and bright codes) can be entered without changing "
     "the code. The packet validator rejects malformed lines, non-object JSON and non-numeric or NaN values.")
heading("5.4 Archived ESP32/Wokwi backup (not Arduino validation)", 2)
para("The following Wokwi record belongs to an earlier ESP32 backup only. It is not a simulation of the "
     "Arduino firmware and is not evidence that the physical sensors have been tested. The archived "
     "firmware was run in the Wokwi ESP32 simulator (`hardware/firmware/esp32_backup/wokwi`) with the "
     "Wokwi NTC temperature sensor (β = 3950) and photoresistor modules, using the earlier ESP32 "
     "divider orientation. Wokwi's NTC module is a 10 kΩ part with a 10 kΩ fixed resistor. The Wokwi "
     "run checks backup software behavior only; it does not validate the physical beta coefficient or "
     "sensor accuracy. Runs were made with the Wokwi CLI, three seconds per setting, and serial lines "
     "were processed by the Python pipeline.")
heading("5.5 Bench procedure (prepared for the hardware stage)", 2)
bullets(["With USB unplugged, verify the NTC is nominally 10 kΩ at 25 °C and measure both fixed resistors on the DMM.",
         "Flash the Uno/Nano sketch; confirm one JSON line per second at 9600 baud and an NTC code near 512 at 25 °C.",
         "Calibrate the thermistor against a thermometer at three temperatures (cold, room, warm water), fit R25 and β, and compare "
         "the converted temperature with the thermometer at three or more points.",
         "Record the LDR code covered and in direct sun, enter them as the dark and bright codes, and confirm the trend of the proxy.",
         "Optionally tape the NTC to a panel or dark plate in sunlight and log the residual for a few hours."])

# 6 ─ Results
heading("6. RESULTS AND DISCUSSION")
heading("6.1 Software verification", 2)
table([["Check", "Result"],
       ["Python unit tests (21)", "All pass"],
       ["Python compile check", "Pass"],
       ["Arduino Uno firmware compile (arduino:avr:uno)", "Pass; see compile log"],
       ["ESP32/Wokwi backup", "Archived software simulation only; not Arduino validation"]],
      [3.2, 3.1], "Software verification results")
para("The unit tests cover the NTC round trip at 25 °C, saturation handling, LDR clamping, the NOCT model "
     "at standard conditions, the curve peak, the dark curve, malformed serial lines, the serial reader, "
     "the residual and over-temperature detector trip/clear behavior, the simulator packets, and the nominal 10 kΩ thermistor conversion. The log is in Appendix B.")
heading("6.2 Archived ESP32/Wokwi simulation (backup only)", 2)
table([["Archived Wokwi setting", "ESP32 JSON line", "Backup dashboard result (ambient 25 °C)"],
       ["55 °C, 1000 lux (default)", "ntc 940, ldr 680", "55.0 °C; proxy 1042 W/m²; T_cell 57.6 °C; r = −2.6 °C, normal"],
       ["35 °C, 1000 lux", "ntc 1614, ldr 680", "35.0 °C; r = −22.6 °C, alarm after 3 samples"],
       ["25 °C, 100 lux", "ntc 2048, ldr 2045", "25.0 °C; proxy 600 W/m²; P_est 0.555 W"],
       ["60 °C, 10 000 lux", "ntc 815, ldr 156", "60.0 °C; proxy 1100 W/m² (clamped); provisional overheat alert after 3 samples"],
       ["0 °C, 1 lux", "ntc 3156, ldr 3938", "0.0 °C; proxy 0 (dark); P_est 0 W"],
       ["80 °C, 50 000 lux", "ntc 462, ldr 52", "80.0 °C; r = +20.6 °C; residual and overheat alerts"]],
      [1.6, 1.4, 3.3], "Historical ESP32 backup simulation; not Arduino results")
para("The archived ESP32 NTC codes agree with the historical 12-bit divider calculation for 0–80 °C. "
     "Those values do not apply to the current Arduino configuration. In this backup simulation the "
     "light proxy is clamped at both ends, and in the 80 °C case the detector raised the flag on the third one-second "
     "packet, as specified, and at the default 55 °C it stayed normal. Wokwi's ADC is ideal. These "
     "historical runs do not test the Arduino firmware or physical sensor accuracy.")
heading("6.3 Offline simulation of one daylight cycle", 2)
figure(FIGS / "fig_sim_day.png", "Offline simulator output: light proxy, temperatures and model power over one "
       "compressed daylight cycle (software data)", width=6.4)
sim = __import__("pandas").read_csv(BEST / "results" / "offline_simulation.csv")
table([["Quantity", "Value"],
       ["Samples", f"{len(sim)} (one compressed daylight cycle)"],
       ["Peak light proxy", f"{sim.irradiance_proxy_w_m2.max():.0f} W/m²"],
       ["Module temperature range (NTC)", f"{sim.module_temp_c.min():.1f} – {sim.module_temp_c.max():.1f} °C"],
       ["Peak cell temperature (NOCT)", f"{sim.cell_temp_est_c.max():.1f} °C"],
       ["Residual range", f"{sim.temp_residual_c.min():.1f} to {sim.temp_residual_c.max():.1f} °C"],
       ["Anomaly flags", f"{int(sim.anomaly.sum())}"],
       ["Peak model power P_est", f"{sim.p_est_w.max():.2f} W"]],
      [2.8, 3.5], "Summary of the offline simulation")
para("The module temperature stays about 3 °C below the cell estimate, as expected for a sensor on the "
     "back of a module, so no anomaly is raised in normal operation.")
heading("6.4 Model I–V and P–V curves", 2)
figure(FIGS / "fig_iv_pv.png", "Illustrative I–V and P–V curves of the reference panel (model)", width=6.4)
table([["Condition", "T_cell", "P_est (MPP)", "V_oc", "I_sc", "V at MPP"],
       ["1000 W/m², 25 °C", "56.2 °C", "0.875 W", "6.53 V", "0.203 A", "5.29 V"],
       ["600 W/m², 25 °C", "43.8 °C", "0.555 W", "6.71 V", "0.121 A", "5.43 V"],
       ["1000 W/m², 45 °C", "76.2 °C", "0.795 W", "6.09 V", "0.205 A", "4.94 V"]],
      [1.6, 0.9, 1.1, 0.9, 0.9, 1.0], "Model operating points")
para("A 20 °C rise in ambient temperature lowers the model maximum power by 9 % and V_oc by 0.44 V, "
     "which is why the module temperature has to be measured. The curve shape is a normalised "
     "approximation whose peak equals P_est; it is not a fitted single-diode model.")
heading("6.5 Detector test with an injected fault", 2)
figure(FIGS / "fig_detector.png", "Residual and detector state with a software-injected +17 °C hot spot "
       "(samples 150–199) and short spikes after it", width=6.4)
para("A 17 °C rise was added to the module temperature for samples 150–199. The detector trips at "
     "sample 152, the third consecutive sample above 12 °C. After the fault, three short spikes to about "
     "10 °C lie between the clear and trip thresholds; they hold the anomaly state instead of toggling "
     "it, and the flag clears at sample 207 after three quiet samples. A single-threshold detector would "
     "have produced several on/off transitions here.")
heading("6.6 Measurement error budget", 2)
table([["Source", "Size", "Effect", "Handling"],
       ["Fixed resistor tolerance (5 %)", "±5 % in R_f", "≈ ±1.1 °C near 25 °C", "Measure on the DMM; enter in config.json"],
       ["NTC R25 and β spread", "±1–5 %", "±1–2 °C typical", "Calibration fit of R25 and β"],
       ["Uno 10-bit ADC quantization", "1 count per code", "≈ 0.09 °C/code near 25 °C by the provisional model",
        "Use mid-range; flag saturation"],
       ["ADC noise", "board-dependent", "not measured", "8-sample average"],
       ["NTC self-heating", "0.625 mW", "calculation only; verify thermal conditions", "Not measured"],
       ["Sensor on backsheet vs cell", "≈ 2–4 °C", "residual offset", "expected_residual_c setting"],
       ["LDR proxy", "not calibrated", "trend only", "Labelled as proxy; never shown as measured W/m²"]],
      [1.7, 1.4, 1.4, 1.8], "Measurement error sources and their handling", size=9.5)
heading("6.7 Discussion", 2)
para("The software results show that the design is internally consistent: the sensor equations, the "
     "model and the detector behave as calculated, and the Arduino firmware compiles. The archived "
     "ESP32 simulation is separate backup evidence and does not validate the current target. These checks "
     "cannot show the accuracy of the real sensors. The largest expected "
     "errors are the thermistor constants and the fixed-resistor tolerance; both are removed by the thermometer "
     "calibration and one DMM measurement. Removing the panel-voltage channel made the build much "
     "simpler; the price is that PV power is now only an estimate, which the dashboard states clearly.")

# 7 ─ Conclusion
heading("7. CONCLUSION AND FUTURE SCOPE")
heading("7.1 Conclusion", 2)
para("A PV condition monitor has been designed around an Arduino Uno/Nano, a required nominal 10 kΩ "
     "thermistor, an LDR, two 10 kΩ fixed resistors and one capacitor. The physical thermistor is not "
     "yet verified, and no hardware measurements have been collected. The Python software converts "
     "readings, estimates expected temperature and power with the NOCT model, distinguishes estimates "
     "from measurements, and detects persistent temperature residuals without chatter. Python tests, "
     "the Uno firmware compile, offline simulation and fault-injection check provide software-only "
     "verification.")
heading("7.2 Limitations", 2)
bullets(["No hardware has been built or measured yet; the pictured 10D-9 is not confirmed as the required 10 kΩ NTC.",
         "The LDR gives a light-level trend, not irradiance in W/m².",
         "PV power and the I–V curves are model estimates; no electrical quantity is measured.",
         "The curve shape is illustrative and not fitted to a real panel."])
heading("7.3 Future scope", 2)
bullets(["Build the circuit, calibrate the thermistor and report the measured temperature comparison.",
         "Add back a panel-voltage channel (a resistor divider across a known load) to measure real power.",
         "Replace the LDR with a small reference cell or a calibrated silicon photodiode.",
         "Log over Wi-Fi to a local server for multi-day monitoring of a rooftop panel."])

# References
heading("REFERENCES")
refs = ["E. Skoplaki and J. A. Palyvos, “On the temperature dependence of photovoltaic module electrical "
        "performance: A review of efficiency/power correlations,” Solar Energy, vol. 83, no. 5, pp. 614–624, 2009.",
        "J. A. Duffie and W. A. Beckman, Solar Engineering of Thermal Processes, 4th ed. Hoboken, NJ: Wiley, 2013.",
        "J. S. Steinhart and S. R. Hart, “Calibration curves for thermistors,” Deep-Sea Research, vol. 15, "
        "no. 4, pp. 497–503, 1968.",
        "Microchip, ATmega328P 8-bit AVR Microcontroller Datasheet; Arduino, Arduino Uno Rev3 documentation.",
        "IEC 61215-2: Terrestrial photovoltaic (PV) modules – Design qualification and type approval; "
        "IEC 61853-1: PV module performance testing and energy rating.",
        "RV College of Engineering, Basic Electrical Engineering / Foundations of Engineering Measurements "
        "laboratory manual (Experiment 9: thermistor characterisation), 2025.",
        "Wokwi, “ESP32 simulation” and “Wokwi CLI” documentation, docs.wokwi.com (archived backup simulation only)."]
for i, r in enumerate(refs, 1):
    para(f"[{i}]  {r}", space_after=4, line=1.3, align=WD_ALIGN_PARAGRAPH.LEFT)

# Appendix
heading("APPENDIX")
heading("A. Arduino Uno/Nano firmware", 2)
code_block(BEST / "hardware" / "firmware" / "arduino_uno_topic8c" / "arduino_uno_topic8c.ino")
heading("B. Python unit test log", 2)
code_block(BEST / "results" / "python_unit_tests.txt", size=7.5)
heading("C. Configuration file (config.json)", 2)
code_block(BEST / "config.json")


page_break()   # rubric / assessment sheet starts on its own page

# Drop empty trailing paragraphs after "Signature of the Faculty" (they spill onto a blank page)
for p in reversed(d.paragraphs):
    if p.text.strip() or p._p.xpath(".//w:drawing") or p._p.xpath(".//w:sectPr"):
        break
    p._p.getparent().remove(p._p)

# ── Page numbers in the footer (not on the cover) ───────────────────────────
sec = d.sections[0]
sec.different_first_page_header_footer = True
fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = fp.add_run()
for tag, val in (("begin", None), ("instr", "PAGE"), ("end", None)):
    if tag == "instr":
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = val
        run._r.append(it)
    else:
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), tag)
        run._r.append(fc)
run.font.name = FONT
run.font.size = Pt(10)

d.save(OUT)
print("saved", OUT, "figures", FIG_N[0], "tables", TAB_N[0])
