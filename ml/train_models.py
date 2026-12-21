"""Clean the data, train and compare three models, and save the best one for the web app."""
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE = Path(__file__).parent
MODEL_OUT = BASE.parent / "app" / "model" / "model_v1.joblib"
LIMITS = {"Attendance": 100, "Assignment_Marks": 20, "CAT_Marks": 20, "Previous_Exam_Marks": 60}
FEATURES = list(LIMITS)

df = pd.read_csv(BASE / "data" / "student_dataset.csv")

# 1. Cleaning: duplicates removed, invalid values turned into missing values
df = df.drop_duplicates()
for col, max_value in LIMITS.items():
    df.loc[(df[col] < 0) | (df[col] > max_value), col] = None
print("Missing values after cleaning:\n", df[FEATURES].isnull().sum(), "\n")

# 2. Features and target. Student_ID and Final_Result are NOT input features.
X, y = df[FEATURES], df["Final_Result"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42)

# 3. Models. Imputation and scaling are inside each pipeline, fitted on training data only.
models = {
    "Logistic Regression": make_pipeline(
        SimpleImputer(strategy="median"), StandardScaler(),
        LogisticRegression(class_weight="balanced", max_iter=1000)),
    "Decision Tree": make_pipeline(
        SimpleImputer(strategy="median"),
        DecisionTreeClassifier(max_depth=5, class_weight="balanced", random_state=42)),
    "Random Forest": make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=42)),
}

rows = []
fig, axes = plt.subplots(1, len(models), figsize=(14, 4))
for ax, (name, model) in zip(axes, models.items()):
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    rows.append({
        "Model": name,
        "Accuracy": accuracy_score(y_test, pred),
        "Precision (Fail)": precision_score(y_test, pred, pos_label="Fail"),
        "Recall (Fail)": recall_score(y_test, pred, pos_label="Fail"),
        "F1 (Fail)": f1_score(y_test, pred, pos_label="Fail"),
    })
    cm = confusion_matrix(y_test, pred, labels=["Fail", "Pass"])
    ConfusionMatrixDisplay(cm, display_labels=["Fail", "Pass"]).plot(ax=ax, colorbar=False)
    ax.set_title(name)
plt.tight_layout(); plt.savefig(BASE / "figures" / "confusion_matrices.png", dpi=120); plt.close()

results = pd.DataFrame(rows).round(3)
results.to_csv(BASE / "model_comparison.csv", index=False)
print(results.to_string(index=False))

# 4. Choose the model with the best Fail recall (F1 breaks ties) and save it
best_name = results.sort_values(["Recall (Fail)", "F1 (Fail)"], ascending=False).iloc[0]["Model"]
MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(models[best_name], MODEL_OUT)
print(f"\nSelected model: {best_name} -> saved to {MODEL_OUT}")
