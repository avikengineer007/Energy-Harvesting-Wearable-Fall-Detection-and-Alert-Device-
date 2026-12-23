"""Multi-stage threshold fall detector and lightweight TinyML classifier."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from sim.simulator import Recording, SensorSample


def accel_mag(s: SensorSample) -> float:
    return math.sqrt(s.ax * s.ax + s.ay * s.ay + s.az * s.az)


def gyro_mag(s: SensorSample) -> float:
    return math.sqrt(s.gx * s.gx + s.gy * s.gy + s.gz * s.gz)


class ThresholdFallDetector:
    """4-stage threshold detector: free-fall -> impact -> orientation -> inactivity."""

    def __init__(
        self,
        freefall_g: float = 0.65,
        impact_g: float = 2.6,
        post_ay_max: float = 0.5,
        inactivity_std_g: float = 0.18,
        sample_rate_hz: int = 50,
    ) -> None:
        self.freefall_g = freefall_g
        self.impact_g = impact_g
        self.post_ay_max = post_ay_max
        self.inactivity_std_g = inactivity_std_g
        self.fs = sample_rate_hz

    def predict(self, samples: Sequence[SensorSample]) -> bool:
        mags = [accel_mag(s) for s in samples]
        n = len(samples)
        ff_window = int(0.5 * self.fs)
        inact_len = int(1.5 * self.fs)

        for i in range(ff_window, n - inact_len - 5):
            if mags[i] >= self.impact_g:
                # Stage 1: Free-fall in preceding 0.5s
                has_freefall = any(m < self.freefall_g for m in mags[i - ff_window : i])
                if not has_freefall:
                    continue

                # Stage 3: Orientation change (upright ay ~ 1.0 -> lying |ay| < 0.5)
                post_slice = samples[i + 5 : i + 5 + inact_len]
                mean_abs_ay = sum(abs(s.ay) for s in post_slice) / len(post_slice)
                if mean_abs_ay > self.post_ay_max:
                    continue

                # Stage 4: Post-fall inactivity
                post_mags = mags[i + 5 : i + 5 + inact_len]
                mean_m = sum(post_mags) / len(post_mags)
                var_m = sum((m - mean_m) ** 2 for m in post_mags) / len(post_mags)
                if math.sqrt(var_m) <= self.inactivity_std_g:
                    return True
        return False


def extract_features(samples: Sequence[SensorSample], sample_rate_hz: int = 50) -> List[float]:
    """Extract 6 lightweight features around the peak acceleration sample."""
    mags = [accel_mag(s) for s in samples]
    peak_idx = max(range(len(mags)), key=lambda idx: mags[idx])

    pre_start = max(0, peak_idx - int(0.6 * sample_rate_hz))
    post_start = min(len(samples) - 1, peak_idx + int(0.2 * sample_rate_hz))
    post_end = min(len(samples), post_start + int(1.5 * sample_rate_hz))

    min_pre_mag = min(mags[pre_start : peak_idx + 1])
    max_mag = mags[peak_idx]
    max_gyro = max(gyro_mag(s) for s in samples[pre_start : min(len(samples), peak_idx + 5)])

    post_samples = samples[post_start:post_end] or samples[peak_idx:]
    post_mags = [accel_mag(s) for s in post_samples]
    post_ay_mean = sum(abs(s.ay) for s in post_samples) / len(post_samples)
    mean_pm = sum(post_mags) / len(post_mags)
    post_std = math.sqrt(sum((m - mean_pm) ** 2 for m in post_mags) / len(post_mags))
    delta_p = post_samples[-1].pressure_hpa - samples[pre_start].pressure_hpa

    return [min_pre_mag, max_mag, max_gyro / 300.0, post_ay_mean, post_std, delta_p]


class TinyMLLogisticDetector:
    """Lightweight logistic regression classifier suitable for Cortex-M4F deployment."""

    def __init__(self, n_features: int = 6) -> None:
        self.weights = [0.0] * n_features
        self.bias = 0.0

    @staticmethod
    def _sigmoid(z: float) -> float:
        z = max(-20.0, min(20.0, z))
        return 1.0 / (1.0 + math.exp(-z))

    def predict_proba(self, features: Sequence[float]) -> float:
        z = sum(w * x for w, x in zip(self.weights, features)) + self.bias
        return self._sigmoid(z)

    def predict(self, samples: Sequence[SensorSample], threshold: float = 0.5) -> bool:
        feats = extract_features(samples)
        return self.predict_proba(feats) >= threshold

    def fit(self, X: Sequence[Sequence[float]], y: Sequence[int], lr: float = 0.2, epochs: int = 300) -> None:
        n = len(X)
        for _ in range(epochs):
            grad_w = [0.0] * len(self.weights)
            grad_b = 0.0
            for xi, yi in zip(X, y):
                pred = self._sigmoid(sum(w * x for w, x in zip(self.weights, xi)) + self.bias)
                err = pred - yi
                for j in range(len(self.weights)):
                    grad_w[j] += err * xi[j]
                grad_b += err
            for j in range(len(self.weights)):
                self.weights[j] -= lr * (grad_w[j] / n)
            self.bias -= lr * (grad_b / n)


@dataclass(frozen=True)
class EvalMetrics:
    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float
    specificity: float


def evaluate_detector(detector: object, recordings: Sequence[Recording]) -> EvalMetrics:
    tp = tn = fp = fn = 0
    for rec in recordings:
        pred = detector.predict(rec.samples)  # type: ignore[attr-defined]
        actual = rec.label == "fall"
        if actual and pred:
            tp += 1
        elif not actual and not pred:
            tn += 1
        elif not actual and pred:
            fp += 1
        else:
            fn += 1
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return EvalMetrics(tp=tp, tn=tn, fp=fp, fn=fn, sensitivity=sens, specificity=spec)


def person_wise_split(
    recordings: Sequence[Recording], test_subjects: Sequence[str]
) -> Tuple[List[Recording], List[Recording]]:
    test_set = set(test_subjects)
    train = [r for r in recordings if r.subject_id not in test_set]
    test = [r for r in recordings if r.subject_id in test_set]
    return train, test
