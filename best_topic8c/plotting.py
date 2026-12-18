"""Prepare dashboard chart data from processed sensor samples."""

from __future__ import annotations

import pandas as pd


def prepare_signal_history(data: pd.DataFrame) -> pd.DataFrame:
    """Return long-form numeric signals, omitting unavailable sensor values."""
    signals = ["irradiance_proxy_w_m2", "cell_temp_est_c", "module_temp_c"]
    plot_data = data[["timestamp", *signals]].copy()
    for signal in signals:
        plot_data[signal] = pd.to_numeric(plot_data[signal], errors="coerce")
    return (
        plot_data.melt(
            id_vars="timestamp",
            value_vars=signals,
            var_name="Signal",
            value_name="Value",
        )
        .dropna(subset=["Value"])
    )
