"""Hysteretic anomaly detection over measured-minus-model residuals."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class AnomalyState:
    residual_c: float
    score_c: float
    anomalous: bool
    changed: bool


class HysteresisResidualDetector:
    """Latch an anomaly after repeated high residuals; clear below a lower band."""

    def __init__(
        self,
        *,
        expected_residual_c: float = 0.0,
        trip_threshold_c: float = 12.0,
        clear_threshold_c: float = 7.0,
        trip_samples: int = 3,
        clear_samples: int = 3,
    ) -> None:
        if not all(
            math.isfinite(value)
            for value in (expected_residual_c, trip_threshold_c, clear_threshold_c)
        ):
            raise ValueError("Detector thresholds must be finite")
        if clear_threshold_c < 0 or trip_threshold_c <= clear_threshold_c:
            raise ValueError("Trip threshold must be greater than a non-negative clear threshold")
        if trip_samples < 1 or clear_samples < 1:
            raise ValueError("Consecutive sample counts must be positive")
        self.expected_residual_c = expected_residual_c
        self.trip_threshold_c = trip_threshold_c
        self.clear_threshold_c = clear_threshold_c
        self.trip_samples = trip_samples
        self.clear_samples = clear_samples
        self.anomalous = False
        self._trip_count = 0
        self._clear_count = 0

    def update(self, residual_c: float) -> AnomalyState:
        if not math.isfinite(residual_c):
            raise ValueError("Residual must be finite")
        score = abs(residual_c - self.expected_residual_c)
        was_anomalous = self.anomalous
        if not self.anomalous:
            self._clear_count = 0
            self._trip_count = self._trip_count + 1 if score >= self.trip_threshold_c else 0
            if self._trip_count >= self.trip_samples:
                self.anomalous = True
                self._trip_count = 0
        else:
            self._trip_count = 0
            self._clear_count = self._clear_count + 1 if score <= self.clear_threshold_c else 0
            if self._clear_count >= self.clear_samples:
                self.anomalous = False
                self._clear_count = 0
        return AnomalyState(residual_c, score, self.anomalous, self.anomalous != was_anomalous)


class OverheatDetector:
    """Latch an over-temperature alert using separate trip and clear bands."""

    def __init__(
        self,
        *,
        trip_threshold_c: float = 60.0,
        clear_threshold_c: float = 55.0,
        trip_samples: int = 3,
        clear_samples: int = 3,
    ) -> None:
        if not all(math.isfinite(value) for value in (trip_threshold_c, clear_threshold_c)):
            raise ValueError("Overheat thresholds must be finite")
        if clear_threshold_c >= trip_threshold_c:
            raise ValueError("Overheat clear threshold must be lower than the trip threshold")
        if trip_samples < 1 or clear_samples < 1:
            raise ValueError("Consecutive sample counts must be positive")
        self.trip_threshold_c = trip_threshold_c
        self.clear_threshold_c = clear_threshold_c
        self.trip_samples = trip_samples
        self.clear_samples = clear_samples
        self.overheating = False
        self._trip_count = 0
        self._clear_count = 0

    def update(self, temperature_c: float) -> bool:
        if not math.isfinite(temperature_c):
            raise ValueError("Temperature must be finite")
        if not self.overheating:
            self._clear_count = 0
            self._trip_count = (
                self._trip_count + 1 if temperature_c >= self.trip_threshold_c else 0
            )
            if self._trip_count >= self.trip_samples:
                self.overheating = True
                self._trip_count = 0
        else:
            self._trip_count = 0
            self._clear_count = (
                self._clear_count + 1 if temperature_c <= self.clear_threshold_c else 0
            )
            if self._clear_count >= self.clear_samples:
                self.overheating = False
                self._clear_count = 0
        return self.overheating
