"""PC sensor-replay simulator for 6-axis IMU + optional barometer at 50 Hz.

Generates realistic waist-worn synthetic fall and ADL (Activities of Daily Living)
streams and replays CSV/in-memory recordings sample-by-sample.
"""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, List, Optional


@dataclass(frozen=True)
class SensorSample:
    timestamp_ms: int
    ax: float  # g
    ay: float  # g
    az: float  # g
    gx: float  # deg/s
    gy: float  # deg/s
    gz: float  # deg/s
    pressure_hpa: float = 1013.25


@dataclass(frozen=True)
class Recording:
    subject_id: str
    label: str  # "fall" or "adl"
    activity: str
    samples: List[SensorSample]


def _add_noise(val: float, std: float, rng: random.Random) -> float:
    return val + rng.gauss(0.0, std)


def generate_recording(
    activity: str,
    subject_id: str = "S01",
    duration_s: float = 6.0,
    sample_rate_hz: int = 50,
    seed: Optional[int] = None,
) -> Recording:
    """Generate a synthetic waist-worn IMU + barometer recording."""
    rng = random.Random(seed)
    n_samples = int(duration_s * sample_rate_hz)
    dt_ms = int(1000 / sample_rate_hz)
    samples: List[SensorSample] = []

    # Subject-specific slight variation
    impact_scale = rng.uniform(0.9, 1.15)
    base_pressure = 1013.25 + rng.uniform(-2.0, 2.0)

    is_fall = activity.startswith("fall_")
    label = "fall" if is_fall else "adl"

    # Event window around t = 2.0s
    event_idx = int(2.0 * sample_rate_hz)

    for i in range(n_samples):
        t_ms = i * dt_ms
        t_s = i / sample_rate_hz
        ax, ay, az = 0.0, 1.0, 0.0  # upright waist: ay ~ +1g
        gx, gy, gz = 0.0, 0.0, 0.0
        pressure = base_pressure

        if activity in ("fall_forward", "fall_backward", "fall_side"):
            if event_idx - 10 <= i < event_idx:
                # Free-fall phase (~200 ms): total accel drops < 0.5g
                ax, ay, az = 0.1, 0.2, 0.1
                gx = 120.0 if activity == "fall_forward" else -110.0
                gz = 90.0 if activity == "fall_side" else 10.0
            elif event_idx <= i < event_idx + 4:
                # Impact phase (~80 ms): sharp spike > 3.0g
                mag = 3.6 * impact_scale
                if activity == "fall_forward":
                    ax, ay, az = 0.5, 0.6, mag
                elif activity == "fall_backward":
                    ax, ay, az = -0.4, 0.5, -mag
                else:
                    ax, ay, az = mag, 0.4, 0.3
                gx, gy, gz = 220.0, 80.0, 150.0
                pressure += 0.12  # ~1m drop
            elif i >= event_idx + 4:
                # Post-fall lying & inactivity (~90 deg orientation change)
                if activity == "fall_forward":
                    ax, ay, az = 0.05, 0.05, 0.99
                elif activity == "fall_backward":
                    ax, ay, az = -0.05, 0.05, -0.99
                else:
                    ax, ay, az = 0.99, 0.05, 0.05
                pressure += 0.12
        elif activity == "adl_sitting_hard":
            if event_idx <= i < event_idx + 5:
                # Hard sit: brief vertical deceleration ~2.1g, no free-fall
                ax, ay, az = 0.1, 2.1 * impact_scale, 0.3
                gx = 60.0
            elif i >= event_idx + 5:
                # Seated: torso stays mostly upright (ay ~ 0.9g)
                ax, ay, az = 0.05, 0.92, 0.38
        elif activity == "adl_lying_down":
            # Gradual transition over 1.5s, no free-fall, no high impact
            if event_idx <= i < event_idx + 75:
                frac = (i - event_idx) / 75.0
                angle = frac * (math.pi / 2.0)
                ay = math.cos(angle)
                az = math.sin(angle)
                gx = 60.0
            elif i >= event_idx + 75:
                ax, ay, az = 0.0, 0.05, 0.99
        elif activity == "adl_running":
            # Periodic 2.5 Hz strides with 2.4g peaks, no inactivity
            phase = 2.0 * math.pi * 2.5 * t_s
            ay = 1.0 + 1.4 * abs(math.sin(phase)) * impact_scale
            ax = 0.3 * math.sin(phase)
            az = 0.2 * math.cos(phase)
            gy = 40.0 * math.sin(phase)
        elif activity == "adl_stairs":
            phase = 2.0 * math.pi * 1.6 * t_s
            ay = 1.0 + 0.8 * abs(math.sin(phase)) * impact_scale
            az = 0.25 * math.sin(phase)
            pressure = base_pressure - 0.05 * t_s  # climbing stairs
        elif activity == "adl_walking":
            phase = 2.0 * math.pi * 1.8 * t_s
            ay = 1.0 + 0.35 * math.sin(phase)
            ax = 0.15 * math.cos(phase)

        samples.append(
            SensorSample(
                timestamp_ms=t_ms,
                ax=_add_noise(ax, 0.03, rng),
                ay=_add_noise(ay, 0.03, rng),
                az=_add_noise(az, 0.03, rng),
                gx=_add_noise(gx, 2.0, rng),
                gy=_add_noise(gy, 2.0, rng),
                gz=_add_noise(gz, 2.0, rng),
                pressure_hpa=_add_noise(pressure, 0.01, rng),
            )
        )

    return Recording(subject_id=subject_id, label=label, activity=activity, samples=samples)


def save_recording_csv(recording: Recording, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp_ms", "ax", "ay", "az", "gx", "gy", "gz", "pressure_hpa"])
        for s in recording.samples:
            writer.writerow([s.timestamp_ms, f"{s.ax:.4f}", f"{s.ay:.4f}", f"{s.az:.4f}",
                             f"{s.gx:.2f}", f"{s.gy:.2f}", f"{s.gz:.2f}", f"{s.pressure_hpa:.3f}"])


def load_recording_csv(path: Path, subject_id: str = "S01", label: str = "adl", activity: str = "unknown") -> Recording:
    samples: List[SensorSample] = []
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            samples.append(
                SensorSample(
                    timestamp_ms=int(row["timestamp_ms"]),
                    ax=float(row["ax"]),
                    ay=float(row["ay"]),
                    az=float(row["az"]),
                    gx=float(row["gx"]),
                    gy=float(row["gy"]),
                    gz=float(row["gz"]),
                    pressure_hpa=float(row["pressure_hpa"]),
                )
            )
    return Recording(subject_id=subject_id, label=label, activity=activity, samples=samples)


def replay_recording(
    recording: Recording,
    callback: Optional[Callable[[SensorSample], None]] = None,
) -> Iterator[SensorSample]:
    """Replay a recording sample-by-sample, optionally invoking a callback."""
    for sample in recording.samples:
        if callback is not None:
            callback(sample)
        yield sample
