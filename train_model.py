import pandas as pd
from sklearn.tree import DecisionTreeClassifier
import pickle

data = {
    "glucose": [90, 160, 100, 95, 180, 120, 150, 85],
    "haemoglobin": [13, 12, 10, 14, 13, 11, 12, 15],
    "cholesterol": [150, 180, 220, 140, 250, 190, 210, 130],
    "result": [
        "Healthy",
        "Diabetes Risk",
        "Anaemia",
        "Healthy",
        "Heart Disease Risk",
        "Anaemia",
        "Diabetes Risk",
        "Healthy"
    ]
}

df = pd.DataFrame(data)

X = df[["glucose", "haemoglobin", "cholesterol"]]
y = df["result"]

model = DecisionTreeClassifier()
model.fit(X, y)

with open("health_model.pkl", "wb") as f:
    pickle.dump(model, f)

print("Model Trained Successfully")