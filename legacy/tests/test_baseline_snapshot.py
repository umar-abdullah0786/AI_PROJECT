"""Regression contract for future adapter; results are research-only."""
from pathlib import Path
import hashlib
import json
import pytest
from src.predict import load_bundle, predict

snapshot = json.loads((Path(__file__).parent / "baseline_snapshot.json").read_text(encoding="utf-8"))

def test_original_artifact_and_feature_order():
    model_path = Path(__file__).parents[1] / "models/final_model.joblib"
    assert hashlib.sha256(model_path.read_bytes()).hexdigest() == snapshot["sha256"]
    assert load_bundle()["symptoms"] == snapshot["ordered_symptoms"]

@pytest.mark.parametrize("case", snapshot["cases"])
def test_frozen_inference(case):
    actual = predict(case["input"])
    expected = case["output"]
    assert [d["disease"] for d in actual["top"]] == [d["disease"] for d in expected["top"]]
    assert [d["prob"] for d in actual["top"]] == pytest.approx([d["prob"] for d in expected["top"]], abs=1e-8)
    assert actual["urgency"] == expected["urgency"]
    assert actual["inconclusive"] == expected["inconclusive"]
    assert actual["follow_up"] == expected["follow_up"]
