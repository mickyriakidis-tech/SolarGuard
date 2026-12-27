import os
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

output_dir = os.path.join(BASE_DIR, "outputs")
os.makedirs(output_dir, exist_ok=True)

# --------------------------------
# 1. SYNTHETIC VALIDATION DATA
# --------------------------------

data = {
    "confidence": [
        "HIGH", "HIGH", "HIGH", "HIGH",
        "MEDIUM", "MEDIUM", "MEDIUM", "MEDIUM",
        "LOW", "LOW", "LOW", "LOW"
    ],

    "predicted": [
        1, 1, 1, 0,
        1, 0, 1, 0,
        1, 0, 0, 1
    ],

    "actual": [
        1, 1, 0, 0,
        1, 0, 0, 0,
        1, 0, 1, 0
    ]
}

df = pd.DataFrame(data)

# --------------------------------
# 2. VALIDATION METRICS
# --------------------------------

df["correct"] = (
    df["predicted"] == df["actual"]
)

accuracy = df["correct"].mean()

print("\nSOLARGUARD - CONFIDENCE VALIDATION")
print("----------------------------------")

print(f"Overall Accuracy: {accuracy:.2%}")

# --------------------------------
# 3. CONFIDENCE GROUP ANALYSIS
# --------------------------------

print("\nACCURACY BY CONFIDENCE")
print("----------------------")

group_results = (
    df.groupby("confidence")["correct"]
    .mean()
    .reindex(["HIGH", "MEDIUM", "LOW"])
)

print(group_results)

# --------------------------------
# 4. FALSE POSITIVES / NEGATIVES
# --------------------------------

false_positives = (
    (df["predicted"] == 1)
    & (df["actual"] == 0)
).sum()

false_negatives = (
    (df["predicted"] == 0)
    & (df["actual"] == 1)
).sum()

print("\nERROR ANALYSIS")
print("--------------")
print("False Positives:", int(false_positives))
print("False Negatives:", int(false_negatives))

# --------------------------------
# 5. CONFUSION MATRIX
# --------------------------------

from sklearn.metrics import confusion_matrix

matrix = confusion_matrix(
    df["actual"],
    df["predicted"],
    labels=[0, 1]
)

print("\nCONFUSION MATRIX")
print(matrix)

# --------------------------------
# 6. VISUALIZATION
# --------------------------------

plt.figure(figsize=(9, 5))

group_results.plot(
    kind="bar",
    title="Accuracy by Confidence Category"
)

plt.ylabel("Accuracy")
plt.xlabel("Confidence")
plt.ylim(0, 1)
plt.grid(axis="y")
plt.tight_layout()

graph_path = os.path.join(
    output_dir, "day18_confidence_validation.png"
)

plt.savefig(graph_path)
plt.show()

# --------------------------------
# 7. SAVE RESULTS
# --------------------------------

results_path = os.path.join(
    output_dir, "day18_validation_results.csv"
)

df.to_csv(results_path, index=False)

print("\nValidation completed!")
print("Graph:", graph_path)
print("Results:", results_path)