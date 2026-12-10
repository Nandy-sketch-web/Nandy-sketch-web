import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    precision_recall_curve
)

# STEP 1: Load dataset
data = pd.read_csv("dataset/water_potability.csv")

X = data.drop("Potability", axis=1)
y = data["Potability"]

# STEP 2: Split into training and temporary data
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y,
    test_size=0.4,
    random_state=42,
    stratify=y
)

# STEP 3: Divide temporary data into validation and test
X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp,
    test_size=0.5,
    random_state=42,
    stratify=y_temp
)

print("Training samples:", len(X_train))
print("Validation samples:", len(X_val))
print("Testing samples:", len(X_test))

# STEP 4: Handle missing values
imputer = SimpleImputer(strategy="median")

X_train = imputer.fit_transform(X_train)
X_val = imputer.transform(X_val)
X_test = imputer.transform(X_test)

# STEP 5: Scale features
scaler = StandardScaler()

X_train = scaler.fit_transform(X_train)
X_val = scaler.transform(X_val)
X_test = scaler.transform(X_test)

# STEP 6: Train Random Forest
model = RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    class_weight="balanced"
)

model.fit(X_train, y_train)

print("\nRandom Forest trained successfully!")

# STEP 7: Get validation probabilities for class 0
val_probabilities = model.predict_proba(X_val)[:, 0]

# STEP 8: Find a suitable threshold
y_val_class0 = (y_val == 0).astype(int)

precision, recall, thresholds = precision_recall_curve(
    y_val_class0,
    val_probabilities
)

# Calculate F2 score for class 0
f2_scores = (
    5 * precision[:-1] * recall[:-1]
    / (4 * precision[:-1] + recall[:-1] + 1e-10)
)

best_index = np.argmax(f2_scores)
best_threshold = thresholds[best_index]

print("\nBEST THRESHOLD:", best_threshold)
print("Validation Class 0 Precision:", precision[best_index])
print("Validation Class 0 Recall:", recall[best_index])

# STEP 9: Evaluate on untouched test data
test_probabilities = model.predict_proba(X_test)[:, 0]

y_pred = np.where(
    test_probabilities >= best_threshold,
    0,
    1
)

print("\nFINAL TEST PERFORMANCE")

print("Accuracy:", accuracy_score(y_test, y_pred))

print(
    "Class 0 Precision:",
    precision_score(y_test, y_pred, pos_label=0)
)

print(
    "Class 0 Recall:",
    recall_score(y_test, y_pred, pos_label=0)
)

print(
    "Class 0 F1 Score:",
    f1_score(y_test, y_pred, pos_label=0)
)

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred, labels=[0, 1]))

print("\nThreshold tuning completed!")

# STEP 10: Save the improved model

import os

os.makedirs("models", exist_ok=True)

model_package = {
    "model": model,
    "imputer": imputer,
    "scaler": scaler,
    "threshold": float(best_threshold)
}

joblib.dump(
    model_package,
    "models/contamination_model.pkl"
)

print("\nImproved model saved successfully!")
print("Saved threshold:", best_threshold)
