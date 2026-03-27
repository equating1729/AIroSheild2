"""Train Random Forest classifier for pollution source identification."""

import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.preprocessing import LabelEncoder
import joblib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feature_eng import SOURCE_FEATURE_COLUMNS, SOURCE_LABELS

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
os.makedirs(MODEL_DIR, exist_ok=True)


def train():
    df = pd.read_csv(os.path.join(DATA_DIR, "source_data.csv"))
    print(f"Source data: {len(df)} samples")
    print(f"Class distribution:\n{df['source'].value_counts()}\n")

    X = df[SOURCE_FEATURE_COLUMNS].values
    le = LabelEncoder()
    le.fit(SOURCE_LABELS)
    y = le.transform(df["source"])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=10,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print("Classification Report:")
    print(classification_report(y_test, y_pred, target_names=SOURCE_LABELS))

    # Save model and label encoder
    joblib.dump(model, os.path.join(MODEL_DIR, "source_rf.joblib"))
    joblib.dump(le, os.path.join(MODEL_DIR, "source_label_encoder.joblib"))
    print(f"Models saved to {MODEL_DIR}/")


if __name__ == "__main__":
    train()
