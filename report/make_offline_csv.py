"""Regenerate results/offline_simulation.csv: 360 simulator packets (one compressed daylight cycle)
passed through the same processing as serial data. Run from E:\\PBL\\BEST: py -3.14 report/make_offline_csv.py"""
import csv
import json
import sys
from pathlib import Path

BEST = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BEST))
from best_topic8c.anomaly import HysteresisResidualDetector, OverheatDetector  # noqa: E402
from best_topic8c.ingestion import process_packet  # noqa: E402
from best_topic8c.simulator import OfflineSimulator  # noqa: E402

config = json.loads((BEST / "config.json").read_text())
sim = OfflineSimulator(config, sample_period_s=240)
det = HysteresisResidualDetector(**config["anomaly"])
overheat = OverheatDetector(**config["overheat"])
rows = [
    process_packet(
        sim.next_packet(), config, det, overheat, source="offline-simulator"
    )
    for _ in range(360)
]
with open(BEST / "results" / "offline_simulation.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("rows", len(rows), "peak P_est %.3f W" % max(r["p_est_w"] for r in rows),
      "anomalies", sum(r["anomaly"] for r in rows))
