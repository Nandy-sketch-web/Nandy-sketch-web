
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from xgboost import XGBClassifier

# STEP 1: Load dataset
data = pd.read_csv("dataset/water_potability.csv")

print("Original dataset shape:", data.shape)

# STEP 2: Separate input and output
X = data.drop("Potability", axis=1)
y = data["Potability"]

# STEP 3: Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# STEP 4: Handle missing values
imputer = SimpleImputer(strategy="median")

X_train = imputer.fit_transform(X_train)
X_test = imputer.transform(X_test)

# STEP 5: Feature scaling
scaler = StandardScaler()

X_train = scaler.fit_transform(X_train)
X_test = scaler.transform(X_test)

# STEP 6: Create XGBoost model
class_ratio = (y_train == 0).sum() / (y_train == 1).sum()

xgb_model = XGBClassifier(
    n_estimators=300,
    max_depth=5,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    scale_pos_weight=class_ratio,
    random_state=42,
    eval_metric="logloss"
)

# STEP 7: Train model
xgb_model.fit(X_train, y_train)

print("\nXGBoost model trained successfully!")

# STEP 8: Make predictions
y_pred = xgb_model.predict(X_test)

# STEP 9: Evaluate model
print("\nXGBOOST MODEL PERFORMANCE")

print("Accuracy:", accuracy_score(y_test, y_pred))
print("Precision:", precision_score(y_test, y_pred, zero_division=0))
print("Recall:", recall_score(y_test, y_pred, zero_division=0))
print("F1 Score:", f1_score(y_test, y_pred, zero_division=0))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# STEP 10: Save model and preprocessing objects
joblib.dump(xgb_model, "models/xgboost_model.pkl")
joblib.dump(imputer, "models/xgb_imputer.pkl")
joblib.dump(scaler, "models/xgb_scaler.pkl")

print("\nXGBoost model and preprocessing files saved!")
