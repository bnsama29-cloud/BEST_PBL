"""Report figures for BEST Topic 8C, drawn from the Arduino design and project code.

Run from E:\\PBL\\BEST:  py -3.14 report/make_figures.py
Writes report/figs/*.png.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon  # noqa: E402
import pandas as pd  # noqa: E402

BEST = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BEST))
from best_topic8c.anomaly import HysteresisResidualDetector  # noqa: E402
from best_topic8c.pv_model import estimate_pv, iv_pv_curves  # noqa: E402
from best_topic8c.sensors import ldr_adc_to_irradiance_proxy, ntc_celsius_to_adc  # noqa: E402

OUT = BEST / "report" / "figs"
OUT.mkdir(parents=True, exist_ok=True)
CFG = json.loads((BEST / "config.json").read_text())
NAVY, TEAL, RED, AMBER, GREEN, GREY = "#1F3A5F", "#0F766E", "#B91C1C", "#B45309", "#2E7D32", "#6B7280"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})


def box(ax, x, y, w, h, text, col, fs=12, shape="rect"):
    if shape == "rect":
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc="white", ec=col, lw=2.2))
    elif shape == "term":
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0.02,rounding_size={h / 2}",
                                    fc=col, ec=col, lw=2.2))
    elif shape == "dec":
        ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)], closed=True,
                             fc="white", ec=col, lw=2.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color="white" if shape == "term" else "#111",
            linespacing=1.3)


def arrow(ax, p, q, label=None, col=NAVY, lpos=0.5, dx=0.12, dy=0.0, conn="arc3"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=18, lw=1.8, color=col,
                                 connectionstyle=conn, shrinkA=0, shrinkB=0))
    if label:
        ax.text(p[0] + (q[0] - p[0]) * lpos + dx, p[1] + (q[1] - p[1]) * lpos + dy, label, fontsize=10.5,
                color=col, ha="left", va="center")


# ── 1. Block diagram ─────────────────────────────────────────────────────────
def block_diagram():
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=300)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    W, H = 2.6, 1.2
    box(ax, 1.6, 4.6, W, H, "NTC probe 10 kΩ\n(beta to confirm)\n10 kΩ div. + 100 nF", RED)
    box(ax, 1.6, 2.2, W, H, "LDR (GL5539)\nlight-level proxy\n10 kΩ divider", AMBER)
    box(ax, 5.0, 3.4, 2.3, 2.1, "Arduino Uno/Nano\nATmega328P, 10-bit\nA0 / A1\n8-sample average", NAVY)
    box(ax, 8.0, 3.4, 2.0, 1.25, "USB serial\nJSON lines\n9600 bd, 1 Hz", NAVY)
    box(ax, 8.0, 1.1, 2.6, 1.5, "Python processing\nvalidate packet\nNTC β-model, LDR proxy\nNOCT model, residual", TEAL)
    box(ax, 11.6, 4.4, 1.9, 1.1, "Streamlit\ndashboard", RED)
    box(ax, 11.6, 2.6, 1.9, 1.0, "Residual +\noverheat alerts", RED)
    box(ax, 11.6, 0.9, 1.9, 1.0, "CSV log", GREY)
    box(ax, 8.0, 5.45, 2.6, 0.75, "Offline simulator\n(no hardware)", GREY, fs=11)
    arrow(ax, (2.9, 4.6), (3.85, 3.9), "A0", dx=-0.05, dy=0.42)
    arrow(ax, (2.9, 2.2), (3.85, 2.9), "A1", dx=-0.05, dy=-0.42)
    arrow(ax, (6.15, 3.4), (7.0, 3.4))
    arrow(ax, (8.0, 2.77), (8.0, 1.85))
    arrow(ax, (8.0, 5.07), (8.0, 4.03), "same packet format", dx=0.1, col=GREY)
    arrow(ax, (9.3, 1.6), (10.65, 4.0))
    arrow(ax, (9.3, 1.4), (10.65, 2.5))
    arrow(ax, (9.3, 0.9), (10.65, 0.9))
    ax.text(6.5, 0.12, "Sensors only: PV power and I–V curves are estimated by the model; nothing electrical is measured.",
            ha="center", fontsize=10.5, color=GREY, style="italic")
    fig.tight_layout()
    fig.savefig(OUT / "fig_block.png")
    plt.close(fig)


def circuit_diagram():
    fig, ax = plt.subplots(figsize=(12, 6), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")

    def line(x1, y1, x2, y2):
        ax.plot([x1, x2], [y1, y2], color=NAVY, lw=2)

    for x, sensor, pin in ((3.2, "10 kΩ NTC", "A0"), (8.5, "LDR", "A1")):
        ax.text(x, 5.55, "5V", ha="center", va="center", fontsize=13, fontweight="bold")
        line(x, 5.3, x, 4.65)
        ax.add_patch(FancyBboxPatch((x - 0.65, 3.75), 1.3, 0.9, boxstyle="round,pad=0.04",
                                    fc="white", ec=NAVY, lw=2))
        ax.text(x, 4.2, "10 kΩ fixed", ha="center", va="center", fontsize=11)
        line(x, 3.75, x, 3.1)
        ax.scatter([x], [3.1], s=35, color=NAVY, zorder=3)
        line(x, 3.1, x + 1.15, 3.1)
        ax.text(x + 1.25, 3.1, pin, ha="left", va="center", fontsize=11)
        ax.add_patch(FancyBboxPatch((x - 0.7, 1.65), 1.4, 0.9, boxstyle="round,pad=0.04",
                                    fc="white", ec=TEAL, lw=2))
        ax.text(x, 2.1, sensor, ha="center", va="center", fontsize=12)
        line(x, 3.1, x, 2.55)
        line(x, 1.65, x, 1.0)
        line(x - 0.35, 1.0, x + 0.35, 1.0)
        line(x - 0.24, 0.82, x + 0.24, 0.82)
        line(x - 0.12, 0.64, x + 0.12, 0.64)
        ax.text(x, 0.25, "GND", ha="center", va="center", fontsize=11)

    # 100 nF bypass capacitor from the NTC ADC node to ground.
    x = 4.35
    line(3.2, 3.1, x, 3.1)
    line(x, 3.1, x, 2.1)
    line(x - 0.3, 2.1, x + 0.3, 2.1)
    line(x - 0.3, 1.88, x + 0.3, 1.88)
    line(x, 1.88, x, 1.0)
    line(x - 0.35, 1.0, x + 0.35, 1.0)
    line(x - 0.24, 0.82, x + 0.24, 0.82)
    line(x - 0.12, 0.64, x + 0.12, 0.64)
    ax.text(x + 0.4, 2.0, "100 nF", ha="left", va="center", fontsize=10)
    ax.text(6, 5.0, "Arduino Uno/Nano sensor dividers", ha="center", fontsize=16, color=NAVY)
    ax.text(6, 0.05, "Use the measured fixed-resistor value and calibrated NTC constants in config.json.",
            ha="center", fontsize=10, color=GREY)
    fig.tight_layout()
    fig.savefig(OUT / "fig_circuit.png", dpi=300)
    svg_path = OUT / "fig_circuit.svg"
    fig.savefig(svg_path)
    svg_lines = svg_path.read_text(encoding="utf-8").splitlines()
    with svg_path.open("w", encoding="utf-8", newline="\n") as svg_file:
        svg_file.write("\n".join(line.rstrip() for line in svg_lines) + "\n")
    plt.close(fig)


# ── 2. Flowchart ─────────────────────────────────────────────────────────────
def flowchart():
    fig, ax = plt.subplots(figsize=(12.5, 11), dpi=300)
    ax.set_xlim(0, 12.5)
    ax.set_ylim(0, 11)
    ax.axis("off")
    ax.text(2.6, 10.75, "Arduino Uno/Nano firmware", ha="center", fontsize=13, fontweight="bold", color=NAVY)
    ax.text(8.6, 10.75, "Python ingestion and dashboard (per packet)", ha="center", fontsize=13,
            fontweight="bold", color=TEAL)
    # firmware column
    x = 2.6
    box(ax, x, 10.1, 2.4, 0.6, "Power on", NAVY, shape="term")
    box(ax, x, 9.0, 3.6, 0.9, "setup(): Serial 9600\n10-bit ADC on A0/A1", NAVY, fs=11)
    box(ax, x, 7.6, 3.2, 1.2, "1 s elapsed?", NAVY, fs=11, shape="dec")
    box(ax, x, 6.1, 3.6, 0.9, "ntc_adc = mean of 8 × analogRead(A0)\nldr_adc = mean of 8 × analogRead(A1)", NAVY, fs=11)
    box(ax, x, 4.9, 3.6, 0.9, "Print JSON line\n{ts_ms, ntc_adc, ldr_adc}", NAVY, fs=11)
    arrow(ax, (x, 9.8), (x, 9.45))
    arrow(ax, (x, 8.55), (x, 8.2))
    arrow(ax, (x, 7.0), (x, 6.55), "yes", dx=0.1)
    arrow(ax, (x, 5.65), (x, 5.35))
    ax.plot([x - 1.6, 0.35, 0.35], [7.6, 7.6, 7.6], color=NAVY, lw=1.8)
    ax.text(0.5, 7.8, "no", fontsize=10.5, color=NAVY)
    ax.plot([x, x, 0.35, 0.35], [4.45, 4.0, 4.0, 8.4], color=NAVY, lw=1.8)
    arrow(ax, (0.35, 8.4), (x - 0.05, 8.4))
    ax.plot([x + 1.8, 5.7, 5.7], [4.9, 4.9, 10.1], color=GREY, lw=1.8)
    arrow(ax, (5.7, 10.1), (7.0, 10.1), col=GREY)
    ax.text(5.95, 7.0, "USB serial, JSON lines", fontsize=10.5, color=GREY, rotation=90, va="center")
    # python column
    x = 8.6
    box(ax, x, 10.1, 3.2, 0.6, "Line or simulator packet", TEAL, shape="term")
    box(ax, x, 9.0, 3.2, 1.2, "Valid JSON\nobject?", TEAL, fs=11, shape="dec")
    box(ax, 11.6, 9.0, 1.4, 0.7, "skip line", GREY, fs=11)
    box(ax, x, 7.5, 4.2, 0.95, "NTC → R → T (β model)\nLDR → irradiance proxy (clamped)", TEAL, fs=11)
    box(ax, x, 6.0, 3.4, 1.3, "NTC code\nsaturated?", TEAL, fs=11, shape="dec")
    box(ax, 11.6, 6.0, 1.5, 0.8, "show 'ADC\nsaturated'", GREY, fs=10.5)
    box(ax, x, 4.4, 4.2, 0.95, "NOCT model: T_cell, P_est, V_oc, I_sc\nresidual = T_module − T_cell", TEAL, fs=11)
    box(ax, x, 2.9, 4.2, 1.25, "Residual: trip |r| ≥ 12 °C × 3; clear ≤ 7 °C × 3\n"
        "Over-temperature: trip ≥ 60 °C × 3; clear ≤ 55 °C × 3 (provisional)", RED, fs=9.5)
    box(ax, x, 1.5, 3.6, 0.7, "Update dashboard + CSV", TEAL, shape="term", fs=11)
    arrow(ax, (x, 9.8), (x, 9.6))
    arrow(ax, (x + 1.6, 9.0), (10.9, 9.0), "no", dx=-0.45, dy=0.2)
    arrow(ax, (x, 8.4), (x, 7.98), "yes", dx=0.1)
    arrow(ax, (x, 7.02), (x, 6.65))
    arrow(ax, (x + 1.7, 6.0), (10.85, 6.0), "yes", dx=-0.5, dy=0.2)
    arrow(ax, (x, 5.35), (x, 4.88), "no", dx=0.1)
    arrow(ax, (x, 3.92), (x, 3.38))
    arrow(ax, (x, 2.42), (x, 1.85))
    ax.plot([11.6, 11.6], [5.6, 1.5], color=GREY, lw=1.8)
    arrow(ax, (11.6, 1.5), (10.4, 1.5), col=GREY)
    ax.text(11.7, 3.6, "model still\nshown; no\nresidual", fontsize=9.5, color=GREY)
    fig.tight_layout()
    fig.savefig(OUT / "fig_flowchart.png")
    plt.close(fig)


# ── 3. Simulated day (offline CSV) ───────────────────────────────────────────
def sim_day():
    d = pd.read_csv(BEST / "results" / "offline_simulation.csv")
    n = range(len(d))
    fig, axes = plt.subplots(3, 1, figsize=(12, 8.2), dpi=300, sharex=True)
    ax = axes[0]
    ax.plot(n, d.irradiance_proxy_w_m2, color=AMBER, lw=2)
    ax.set_ylabel("light proxy\n(W/m²)")
    ax = axes[1]
    ax.plot(n, d.module_temp_c, color=RED, lw=2, label="module (NTC, converted)")
    ax.plot(n, d.cell_temp_est_c, color=NAVY, lw=2, ls="--", label="cell estimate (NOCT)")
    ax.plot(n, d.ambient_temp_c, color=GREY, lw=1.5, label="ambient")
    ax.set_ylabel("temperature\n(°C)")
    ax.legend(loc="upper left", fontsize=10.5, ncol=3)
    ax = axes[2]
    ax.plot(n, d.p_est_w, color=NAVY, lw=2, label="model P_est (MPP), 6 V / 1 W reference panel")
    ax.set_ylabel("power (W)")
    ax.legend(loc="upper left", fontsize=10.5)
    ax.set_xlabel("sample number (360 samples = one compressed daylight cycle)")
    for a in axes:
        a.grid(alpha=0.3)
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Offline simulator: one compressed daylight cycle (software data, not a measured run)",
                 color=NAVY, fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim_day.png")
    plt.close(fig)


# ── 4. I-V / P-V at three conditions with the 47 Ω load line ─────────────────
def iv_pv():
    pv = {k: float(v) for k, v in CFG["pv_module"].items()}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)
    rows = []
    for g, ta, col in ((1000, 25, NAVY), (600, 25, TEAL), (1000, 45, RED)):
        e = estimate_pv(g, ta, **pv)
        v, i, p = iv_pv_curves(e)
        lab = f"{g} W/m², {ta} °C amb."
        a1.plot(v, [x * 1000 for x in i], color=col, lw=2, label=lab)
        a2.plot(v, p, color=col, lw=2, label=lab)
        k = max(range(len(p)), key=p.__getitem__)
        a2.plot(v[k], p[k], "o", color=col)
        rows.append((g, ta, e.cell_temp_est_c, e.p_est_w, e.voc_est_v, e.isc_est_a, v[k]))
    a1.set_xlim(0, 8)
    a1.set_ylim(0, 230)
    a1.set_xlabel("panel voltage (V)")
    a1.set_ylabel("current (mA)")
    a2.set_xlabel("panel voltage (V)")
    a2.set_ylabel("power (W)")
    a2.set_xlim(0, 8)
    for a in (a1, a2):
        a.grid(alpha=0.3)
        a.legend(fontsize=10)
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Illustrative I–V and P–V curves (model) — dots: maximum power point",
                 color=NAVY, fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "fig_iv_pv.png")
    plt.close(fig)
    return rows


# ── 5. Sensor transfer curves ────────────────────────────────────────────────
def sensors():
    s = CFG["sensors"]
    bits = int(CFG["adc"]["bits"])
    vcc_v = float(CFG["adc"]["vcc_v"])
    adc_max = (1 << bits) - 1
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5), dpi=300)
    ts = list(range(0, 101, 2))
    codes = [ntc_celsius_to_adc(t, bits=bits, vcc_v=vcc_v, fixed_resistor_ohm=s["ntc_fixed_resistor_ohm"],
                                r25_ohm=s["ntc_r25_ohm"], beta_k=s["ntc_beta_k"], t25_c=s["ntc_t25_c"]) for t in ts]
    a1.plot(ts, codes, color=RED, lw=2.2)
    for t in (25, 35, 60):
        c = ntc_celsius_to_adc(t, bits=bits, vcc_v=vcc_v, fixed_resistor_ohm=s["ntc_fixed_resistor_ohm"],
                               r25_ohm=s["ntc_r25_ohm"], beta_k=s["ntc_beta_k"], t25_c=s["ntc_t25_c"])
        a1.plot(t, c, "o", color=NAVY)
        a1.annotate(f"{t} °C → {c}", (t, c), xytext=(8, 6), textcoords="offset points", fontsize=10.5)
    a1.set_xlabel("NTC temperature (°C)")
    a1.set_ylabel(f"A0 ADC code ({bits}-bit)")
    a1.set_title("NTC divider (10 kΩ nominal, beta provisional)", fontsize=12)
    codes = list(range(0, adc_max + 1, max(1, adc_max // 256)))
    proxy = [ldr_adc_to_irradiance_proxy(c, bits=bits, dark_adc=s["ldr_dark_adc"], bright_adc=s["ldr_bright_adc"],
                                         maximum_w_m2=s["irradiance_proxy_max_w_m2"])[0] for c in codes]
    a2.plot(codes, proxy, color=AMBER, lw=2.2)
    for label, c in (("dark endpoint", s["ldr_dark_adc"]), ("bright endpoint", s["ldr_bright_adc"])):
        pr = ldr_adc_to_irradiance_proxy(c, bits=bits, dark_adc=s["ldr_dark_adc"], bright_adc=s["ldr_bright_adc"],
                                         maximum_w_m2=s["irradiance_proxy_max_w_m2"])[0]
        a2.plot(c, pr, "o", color=NAVY)
        a2.annotate(f"{label} → {c}", (c, pr), xytext=(8, 6), textcoords="offset points", fontsize=10)
    a2.set_xlabel(f"A1 ADC code ({bits}-bit)")
    a2.set_ylabel("light proxy (W/m²)")
    a2.set_title("LDR mapping (provisional endpoints; clamped)", fontsize=12)
    for a in (a1, a2):
        a.grid(alpha=0.3)
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "fig_sensors.png")
    plt.close(fig)


# ── 6. Detector with an injected hot-spot residual ───────────────────────────
def detector():
    d = pd.read_csv(BEST / "results" / "offline_simulation.csv")
    a = CFG["anomaly"]
    det = HysteresisResidualDetector(expected_residual_c=a["expected_residual_c"],
                                     trip_threshold_c=a["trip_threshold_c"], clear_threshold_c=a["clear_threshold_c"],
                                     trip_samples=a["trip_samples"], clear_samples=a["clear_samples"])
    res, flag = [], []
    for k, r in enumerate(d.temp_residual_c):
        r = float(r)
        if 150 <= k < 200:
            r += 17.0                   # software fault: module 17 °C hotter than the model
        if 200 <= k < 206 and k % 2 == 0:
            r += 13.0                   # brief spikes after the fault: must not re-trip
        res.append(r)
        flag.append(det.update(r).anomalous)
    trip = flag.index(True)
    clear = trip + flag[trip:].index(False)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 5.8), dpi=300, sharex=True,
                                 gridspec_kw={"height_ratios": [3, 1]})
    a1.plot(res, color=NAVY, lw=1.8, label="residual T_module − T_cell")
    a1.axhline(a["trip_threshold_c"], color=RED, ls="--", label="trip 12 °C")
    a1.axhline(a["clear_threshold_c"], color=GREEN, ls="--", label="clear 7 °C")
    a1.axvspan(150, 200, color=RED, alpha=0.08)
    a1.text(160, 9.0, "injected fault +17 °C (samples 150–199)", color=RED, fontsize=10.5)
    a1.set_ylabel("°C")
    a1.legend(loc="upper left", fontsize=10)
    a2.step(range(len(flag)), [int(f) for f in flag], color=RED, lw=2, where="post")
    a2.set_yticks([0, 1])
    a2.set_yticklabels(["normal", "ANOMALY"])
    a2.set_xlabel("sample number")
    a2.set_xlim(100, 260)
    for a_ in (a1, a2):
        a_.grid(alpha=0.3)
        a_.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"Hysteresis detector: trips at sample {trip} (3rd high sample), clears at {clear}; "
                 "short spikes after the fault delay clearing (no chatter)", color=NAVY, fontsize=12.5)
    fig.tight_layout()
    fig.savefig(OUT / "fig_detector.png")
    plt.close(fig)
    return trip, clear


block_diagram()
circuit_diagram()
flowchart()
sim_day()
rows = iv_pv()
sensors()
t, c = detector()
for r in rows:
    print("G=%d Ta=%d Tc=%.1f Pest=%.3f Voc=%.2f Isc=%.3f Vmpp=%.2f" % r)
print("detector trip", t, "clear", c)
print("saved to", OUT)
