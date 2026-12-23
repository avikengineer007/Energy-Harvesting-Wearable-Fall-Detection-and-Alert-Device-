from sim.simulator import generate_recording
from ml.detector import (
    ThresholdFallDetector,
    TinyMLLogisticDetector,
    evaluate_detector,
    extract_features,
    person_wise_split,
)

ACTIVITIES = [
    "fall_forward",
    "fall_backward",
    "fall_side",
    "adl_sitting_hard",
    "adl_lying_down",
    "adl_running",
    "adl_stairs",
    "adl_walking",
]


def _build_dataset():
    recs = []
    for s_idx in range(1, 13):
        subj = f"S{s_idx:02d}"
        for a_idx, act in enumerate(ACTIVITIES):
            recs.append(generate_recording(act, subject_id=subj, seed=s_idx * 100 + a_idx))
    return recs


def test_threshold_and_tinyml_on_unseen_subjects():
    recs = _build_dataset()
    train_recs, test_recs = person_wise_split(recs, test_subjects=["S09", "S10", "S11", "S12"])

    # 1. Threshold detector
    thresh = ThresholdFallDetector()
    m_thresh = evaluate_detector(thresh, test_recs)
    assert m_thresh.sensitivity >= 0.90, f"Threshold sensitivity {m_thresh.sensitivity:.2f} < 0.90"
    assert m_thresh.specificity >= 0.95, f"Threshold specificity {m_thresh.specificity:.2f} < 0.95"

    # 2. TinyML detector trained only on train_recs
    X_train = [extract_features(r.samples) for r in train_recs]
    y_train = [1 if r.label == "fall" else 0 for r in train_recs]
    tinyml = TinyMLLogisticDetector()
    tinyml.fit(X_train, y_train, lr=0.25, epochs=400)

    m_ml = evaluate_detector(tinyml, test_recs)
    assert m_ml.sensitivity >= 0.90, f"TinyML sensitivity {m_ml.sensitivity:.2f} < 0.90"
    assert m_ml.specificity >= 0.95, f"TinyML specificity {m_ml.specificity:.2f} < 0.95"
