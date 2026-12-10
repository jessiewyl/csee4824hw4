import numpy as np
import pandas as pd
import joblib
import subprocess

df = pd.read_csv("training_data.csv")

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

features = [
    "arch_code",
    "type_code",
    "log_n",
    "record_width",
    "ascending",
    "descending",
    "duplicate_rate"
]

X = df[features]

model = joblib.load("selector_model.joblib")
python_predictions = model.predict(X)

input_text = "\n".join(
    " ".join(map(str, row))
    for row in X.to_numpy()
) + "\n"

result = subprocess.run(
    ["./test_selector"],
    input=input_text,
    text=True,
    capture_output=True,
    check=True
)

cpp_predictions = np.array(
    result.stdout.splitlines()
)

assert len(cpp_predictions) == len(python_predictions)

matches = cpp_predictions == python_predictions

print("Total samples:", len(matches))
print("Matching predictions:", matches.sum())
print("Mismatches:", (~matches).sum())
print("Consistency:", f"{matches.mean():.2%}")

df["python_prediction"] = python_predictions
df["cpp_prediction"] = cpp_predictions
df["match"] = matches

df.to_csv("selector_validation.csv", index=False)

print("Saved selector_validation.csv")

assert matches.all(), "Prediction mismatch!"
