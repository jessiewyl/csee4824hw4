import numpy as np
import pandas as pd
import joblib

from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.model_selection import GroupKFold, cross_val_predict

df = pd.read_csv("training_data.csv")

# Encode categorical features
df["arch_code"] = df["architecture"].map({
    "intel": 0,
    "amd": 1
})

df["type_code"] = df["type"].map({
    "u32": 0,
    "f32": 1,
    "rec": 2
})

df["log_n"] = np.log2(df["n"])

feature_names = [
    "arch_code",
    "type_code",
    "log_n",
    "record_width",
    "ascending",
    "descending",
    "duplicate_rate"
]

X = df[feature_names]
y = df["winner"]

model = DecisionTreeClassifier(
    max_depth=5,
    min_samples_leaf=2,
    random_state=42
)

# Keep identical workloads on both machines
# in the same cross-validation fold.
groups = df.groupby(["type", "dist", "n"]).ngroup()

cv_predictions = cross_val_predict(
    model, X, y,
    groups=groups,
    cv=GroupKFold(n_splits=5)
)

baseline_accuracy = (y == "spreadsort").mean()
cv_accuracy = (cv_predictions == y).mean()

# Train the final model on all Part 2 data
model.fit(X, y)

print("Always-Spreadsort accuracy:",
      f"{baseline_accuracy:.2%}")

print("Cross-validation accuracy:",
      f"{cv_accuracy:.2%}")

print("Training accuracy:",
      f"{model.score(X, y):.2%}")

print("Tree depth:", model.get_depth())
print("Number of leaves:", model.get_n_leaves())

rules = export_text(
    model,
    feature_names=feature_names,
    decimals=6
)

print("\nDecision rules:")
print(rules)

print("\nFeature importance:")
print(pd.Series(
    model.feature_importances_,
    index=feature_names
).sort_values(ascending=False))

joblib.dump(model, "selector_model.joblib")

with open("decision_rules.txt", "w") as f:
    f.write(rules)

print("\nSaved selector_model.joblib")
print("Saved decision_rules.txt")
