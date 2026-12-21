"""Loads the trained model once and makes predictions."""
from pathlib import Path

import joblib
import pandas as pd

MODEL_VERSION = "v1"
MODEL_PATH = Path(__file__).parent / "model" / "model_v1.joblib"
FEATURES = ["Attendance", "Assignment_Marks", "CAT_Marks", "Previous_Exam_Marks"]
_model = None


def _get_model():
    global _model
    if _model is None:
        _model = joblib.load(MODEL_PATH)
    return _model


def predict(attendance, assignment, cat, previous_exam):
    """Return ("Pass" or "Fail", probability of Fail)."""
    model = _get_model()
    X = pd.DataFrame([[attendance, assignment, cat, previous_exam]], columns=FEATURES)
    label = str(model.predict(X)[0])
    fail_index = list(model.classes_).index("Fail")
    return label, round(float(model.predict_proba(X)[0][fail_index]), 3)
