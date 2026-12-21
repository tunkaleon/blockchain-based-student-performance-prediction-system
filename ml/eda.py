"""Exploratory data analysis: data quality checks and charts saved to ml/figures/."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                       # save charts without opening a window
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).parent
FIG = BASE / "figures"
FIG.mkdir(exist_ok=True)
FEATURES = ["Attendance", "Assignment_Marks", "CAT_Marks", "Previous_Exam_Marks"]

df = pd.read_csv(BASE / "data" / "student_dataset.csv")

print("Shape:", df.shape)
print("\nMissing values:\n", df.isnull().sum())
print("\nDuplicate rows:", df.duplicated().sum())
print("\nInvalid CAT marks (> 20):", (df["CAT_Marks"] > 20).sum())
print("\nClass balance:\n", df["Final_Result"].value_counts())
print("\nSummary statistics:\n", df[FEATURES].describe().round(2))

# 1. Class balance
df["Final_Result"].value_counts().plot(kind="bar", color=["#4C72B0", "#DD8452"])
plt.title("Pass and Fail distribution")
plt.ylabel("Number of students")
plt.tight_layout(); plt.savefig(FIG / "class_balance.png", dpi=120); plt.close()

# 2. Histogram of each feature
df[FEATURES].hist(bins=20, figsize=(10, 6))
plt.suptitle("Distribution of academic features")
plt.tight_layout(); plt.savefig(FIG / "feature_histograms.png", dpi=120); plt.close()

# 3. Feature values for Pass vs Fail
fig, axes = plt.subplots(1, 4, figsize=(14, 4))
for ax, col in zip(axes, FEATURES):
    df.boxplot(column=col, by="Final_Result", ax=ax)
    ax.set_title(col); ax.set_xlabel("")
plt.suptitle("Features by final result")
plt.tight_layout(); plt.savefig(FIG / "features_by_result.png", dpi=120); plt.close()

# 4. Correlation heatmap
corr = df[FEATURES].corr()
plt.imshow(corr, cmap="Blues", vmin=0, vmax=1)
plt.xticks(range(4), FEATURES, rotation=30, ha="right"); plt.yticks(range(4), FEATURES)
for i in range(4):
    for j in range(4):
        plt.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center")
plt.colorbar(); plt.title("Correlation between features")
plt.tight_layout(); plt.savefig(FIG / "correlation.png", dpi=120); plt.close()

print("\nCharts saved in", FIG)
