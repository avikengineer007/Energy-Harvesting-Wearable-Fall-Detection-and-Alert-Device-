from pathlib import Path
from sim.simulator import (
    generate_recording,
    load_recording_csv,
    replay_recording,
    save_recording_csv,
)


def test_generate_and_replay_fall():
    rec = generate_recording("fall_forward", subject_id="S01", duration_s=6.0, sample_rate_hz=50, seed=42)
    assert rec.label == "fall"
    assert len(rec.samples) == 300
    seen = []
    list(replay_recording(rec, callback=seen.append))
    assert len(seen) == 300
    assert seen[0].timestamp_ms == 0
    assert seen[-1].timestamp_ms == 5980


def test_csv_roundtrip(tmp_path: Path):
    rec = generate_recording("adl_running", subject_id="S02", duration_s=2.0, seed=7)
    csv_path = tmp_path / "run.csv"
    save_recording_csv(rec, csv_path)
    loaded = load_recording_csv(csv_path, subject_id="S02", label="adl", activity="adl_running")
    assert len(loaded.samples) == len(rec.samples)
    assert abs(loaded.samples[0].ay - rec.samples[0].ay) < 1e-3
