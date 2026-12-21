"""Generate a synthetic student dataset (fictional data) for the capstone."""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "data" / "student_dataset.csv"

rng = np.random.default_rng(42)   # fixed seed: the same dataset every run
N = 1200

# Assumption 1: each student has a hidden "ability" that affects all marks.
ability = rng.normal(0, 1, N)

# Assumption 2: marks depend on ability plus personal random variation.
attendance = np.clip(72 + 14 * ability + rng.normal(0, 10, N), 0, 100).round(0)
assignment = np.clip(12.5 + 3.0 * ability + rng.normal(0, 2.5, N), 0, 20).round(1)
cat = np.clip(11.5 + 3.2 * ability + rng.normal(0, 2.5, N), 0, 20).round(1)
previous_exam = np.clip(35 + 9 * ability + rng.normal(0, 7, N), 0, 60).round(0)

# Assumption 3: the result depends on a weighted score plus random noise,
# so it is NOT fully determined by a simple formula.
score = (0.20 * attendance / 100 + 0.20 * assignment / 20
         + 0.25 * cat / 20 + 0.35 * previous_exam / 60)
noise = rng.normal(0, 0.07, N)
final_result = np.where(score + noise >= 0.58, "Pass", "Fail")

df = pd.DataFrame({
    "Student_ID": [f"STU{i:04d}" for i in range(1, N + 1)],
    "Attendance": attendance,
    "Assignment_Marks": assignment,
    "CAT_Marks": cat,
    "Previous_Exam_Marks": previous_exam,
    "Final_Result": final_result,
})

# Add a few realistic data problems on purpose, so the cleaning step can be shown.
df.loc[rng.choice(N, 15, replace=False), "Attendance"] = np.nan      # missing values
df.loc[rng.choice(N, 5, replace=False), "CAT_Marks"] = 25            # invalid (> 20)
df = pd.concat([df, df.sample(5, random_state=1)], ignore_index=True)  # duplicates

OUT.parent.mkdir(exist_ok=True)
df.to_csv(OUT, index=False)
print("Saved", OUT)
print(df.shape)
print(df["Final_Result"].value_counts(normalize=True).round(3))
