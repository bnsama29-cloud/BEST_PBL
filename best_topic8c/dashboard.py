"""Streamlit dashboard; runs offline by default."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from best_topic8c.anomaly import HysteresisResidualDetector, OverheatDetector
from best_topic8c.ingestion import SerialJsonReader, process_packet
from best_topic8c.pv_model import estimate_pv, iv_pv_curves
from best_topic8c.plotting import prepare_signal_history
from best_topic8c.simulator import OfflineSimulator


ROOT = Path(__file__).resolve().parents[1]


def load_config() -> dict:
    config_path = Path(os.environ.get("BEST_CONFIG_PATH", "config.json"))
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    with config_path.open(encoding="utf-8") as file:
        return json.load(file)


def create_detector(config: dict) -> HysteresisResidualDetector:
    return HysteresisResidualDetector(**config["anomaly"])


def create_overheat_detector(config: dict) -> OverheatDetector:
    return OverheatDetector(**config["overheat"])


st.set_page_config(page_title="BEST Topic 8C | PV Monitor", layout="wide")
st.title("Team 8C — Virtual Solar Irradiance and PV Temperature Monitor")
st.caption(
    "Offline simulator is the default. LDR light level is only a rough, uncalibrated "
    "irradiance proxy. PV power is estimated from the light proxy and the NOCT model; "
    "it is not measured. Efficiency is relative to STC, not absolute module efficiency."
)

config = load_config()
if "samples" not in st.session_state:
    st.session_state.samples = []
if "simulator" not in st.session_state:
    st.session_state.simulator = OfflineSimulator(config)
if "detector" not in st.session_state:
    st.session_state.detector = create_detector(config)
if "overheat_detector" not in st.session_state:
    st.session_state.overheat_detector = create_overheat_detector(config)

serial_source_label = f"Serial ({config.get('board', {}).get('label', 'Arduino Uno')})"
source = st.sidebar.radio("Data source", ["Offline simulator", serial_source_label])
ambient_default = st.sidebar.number_input("Ambient temperature (°C)", value=25.0, step=1.0)
port = ""
auto_update_label = (
    "Auto-generate every 2 seconds"
    if source == "Offline simulator"
    else "Auto-read every 2 seconds"
)
auto_update = st.sidebar.checkbox(
    auto_update_label,
    value=True,
    help="Automatically add a new sample every 2 seconds.",
)
read_requested = False
generate_requested = False
if source == "Offline simulator":
    generate_requested = st.sidebar.button("Generate next sample", type="primary")
else:
    port = st.sidebar.text_input(
        "Serial port",
        value="COM7",
        help="Arduino Uno port (currently COM7); check Tools > Port in Arduino IDE if it differs.",
    )
    read_requested = st.sidebar.button("Read serial sample", type="primary")

clear_requested = st.sidebar.button("Clear history")

if read_requested:
    st.session_state.pending_manual_read = True
if generate_requested:
    st.session_state.pending_offline_sample = True
if clear_requested:
    st.session_state.pending_clear_history = True

if not auto_update or source == "Offline simulator":
    live_reader = st.session_state.pop("live_serial_reader", None)
    if live_reader is not None:
        live_reader.close()


@st.fragment(run_every="2s" if auto_update else None)
def render_dashboard(
    selected_source: str,
    serial_port: str,
    ambient_temp: float,
    continuous_update: bool,
) -> None:
    should_read = st.session_state.pop("pending_manual_read", False)
    should_generate = st.session_state.pop("pending_offline_sample", False)
    clear_history = st.session_state.pop("pending_clear_history", False)

    if clear_history:
        st.session_state.samples = []
        st.session_state.detector = create_detector(config)
        st.session_state.overheat_detector = create_overheat_detector(config)

    packet = None
    if (
        not clear_history
        and selected_source == "Offline simulator"
        and (should_generate or continuous_update)
    ):
        packet = st.session_state.simulator.next_packet()
    elif (
        not clear_history
        and selected_source != "Offline simulator"
        and (should_read or continuous_update)
    ):
        try:
            serial_cfg = config["serial"]
            baud = int(serial_cfg["baud"])
            timeout_s = float(serial_cfg["timeout_s"])
            clean_port = serial_port.strip()
            if not clean_port:
                raise ValueError("Enter the Arduino COM port shown in Arduino IDE.")
            if continuous_update:
                reader = st.session_state.get("live_serial_reader")
                if reader is None or reader.port != clean_port or reader.baud != baud:
                    if reader is not None:
                        reader.close()
                    reader = SerialJsonReader(
                        clean_port,
                        baud=baud,
                        timeout_s=timeout_s,
                        keep_open=True,
                    )
                    st.session_state.live_serial_reader = reader
            else:
                reader = SerialJsonReader(
                    clean_port, baud=baud, timeout_s=timeout_s
                )
            previous_lines = reader.received_lines
            previous_malformed = reader.malformed_lines
            packet = reader.read_packet(discard_pending=continuous_update)
            if packet is None:
                new_lines = reader.received_lines - previous_lines
                new_malformed = reader.malformed_lines - previous_malformed
                if new_lines == 0:
                    st.warning(
                        "No serial data received. Check the selected COM port, 9600 baud, "
                        "uploaded Arduino sketch, and close Serial Monitor."
                    )
                else:
                    st.warning(
                        f"No valid JSON packet received ({new_malformed} malformed "
                        f"of {new_lines} received line(s))."
                    )
        except Exception as exc:
            live_reader = st.session_state.pop("live_serial_reader", None)
            if live_reader is not None:
                live_reader.close()
            st.error(f"Serial input unavailable: {exc}")

    if packet is not None:
        try:
            row = process_packet(
                packet,
                config,
                st.session_state.detector,
                st.session_state.overheat_detector,
                source="simulator"
                if selected_source == "Offline simulator"
                else "serial",
                ambient_temp_c=ambient_temp,
            )
            st.session_state.samples.append(row)
            st.session_state.samples = st.session_state.samples[-500:]
        except (ValueError, KeyError) as exc:
            st.error(f"Rejected input packet: {exc}")

    if continuous_update:
        mode = (
            "Generating synthetic samples"
            if selected_source == "Offline simulator"
            else "Auto-reading one Arduino sample"
        )
        st.caption(f"{mode} every 2 seconds.")
    if not st.session_state.samples:
        st.info("No samples yet. Read a serial sample or generate an offline sample to begin.")
        return

    data = pd.DataFrame(st.session_state.samples)
    latest = data.iloc[-1]
    metric_cols = st.columns(5)
    metric_cols[0].metric("LDR irradiance proxy", f"{latest.irradiance_proxy_w_m2:.0f} W/m²")
    metric_cols[1].metric(
        "Estimated PV power",
        f"{latest.p_est_w:.3f} W",
        help="Inferred from irradiance proxy and NOCT model; not a direct panel measurement.",
    )
    metric_cols[2].metric(
        "Module/backsheet temperature",
        "ADC saturated" if pd.isna(latest.module_temp_c) else f"{latest.module_temp_c:.1f} °C",
    )
    metric_cols[3].metric(
        "Residual anomaly",
        "ALERT" if latest.anomaly else "Normal",
        delta=f"{latest.residual_score_c:.1f} °C residual score"
        if pd.notna(latest.residual_score_c)
        else None,
    )
    metric_cols[4].metric(
        "Over-temperature",
        "ALERT" if latest.overheat_alert else "Normal",
        help=(
            "Provisional rule: measured module temperature ≥ 60 °C for 3 consecutive samples; "
            "clears at ≤ 55 °C for 3 samples. Confirm against the panel datasheet."
        ),
    )

    left, right = st.columns(2)
    with left:
        st.subheader("PV output estimate")
        st.plotly_chart(
            px.line(
                data,
                x="timestamp",
                y="p_est_w",
                labels={"p_est_w": "Estimated DC power (W)"},
            ),
            width="stretch",
        )
        st.plotly_chart(
            px.line(
                prepare_signal_history(data),
                x="timestamp",
                y="Value",
                color="Signal",
                labels={"Value": "Value", "Signal": "Signal"},
            ),
            width="stretch",
        )
        st.plotly_chart(
            px.line(
                data.sort_values("cell_temp_est_c"),
                x="cell_temp_est_c",
                y="relative_efficiency_pct",
                labels={
                    "cell_temp_est_c": "Estimated cell temperature (°C)",
                    "relative_efficiency_pct": "Relative efficiency (% of STC)",
                },
                title="Modelled relative efficiency vs temperature",
            ),
            width="stretch",
        )
    with right:
        st.subheader("Latest model curves (illustrative)")
        pv_cfg = config["pv_module"]
        estimate = estimate_pv(
            float(latest.irradiance_proxy_w_m2),
            float(latest.ambient_temp_c),
            p_stc_w=float(pv_cfg["p_stc_w"]),
            voc_stc_v=float(pv_cfg["voc_stc_v"]),
            isc_stc_a=float(pv_cfg["isc_stc_a"]),
            noct_c=float(pv_cfg["noct_c"]),
            pmax_temp_coeff_per_c=float(pv_cfg["pmax_temp_coeff_per_c"]),
            isc_temp_coeff_per_c=float(pv_cfg["isc_temp_coeff_per_c"]),
            voc_temp_coeff_per_c=float(pv_cfg["voc_temp_coeff_per_c"]),
        )
        voltage, current, power = iv_pv_curves(estimate)
        iv_frame = pd.DataFrame(
            {"Voltage (V)": voltage, "Current (A)": current, "Power (W)": power}
        )
        st.plotly_chart(
            px.line(iv_frame, x="Voltage (V)", y="Current (A)", title="Illustrative I–V curve"),
            width="stretch",
        )
        st.plotly_chart(
            px.line(iv_frame, x="Voltage (V)", y="Power (W)", title="Illustrative P–V curve"),
            width="stretch",
        )

    st.subheader("Recent samples")
    st.dataframe(data.tail(20), width="stretch", hide_index=True)


render_dashboard(
    source,
    port,
    float(ambient_default),
    auto_update,
)
