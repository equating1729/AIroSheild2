"""Train XGBoost model for AQI prediction."""

import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb
import joblib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feature_eng import create_aqi_features, FEATURE_COLUMNS

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
os.makedirs(MODEL_DIR, exist_ok=True)


def train():
    # Load data — train on one station for simplicity
    df = pd.read_csv(os.path.join(DATA_DIR, "aqi_data.csv"))
    station = df["station"].unique()[0]
    df_station = df[df["station"] == station].copy()
    print(f"Training on station: {station} ({len(df_station)} rows)")

    # Feature engineering
    df_feat = create_aqi_features(df_station)

    # Target: AQI value (could shift for future prediction, but for demo use current)
    # For 6-hour ahead prediction, shift target
    df_feat["target_aqi"] = df_feat["aqi"].shift(-6)
    df_feat = df_feat.dropna(subset=["target_aqi"])

    X = df_feat[FEATURE_COLUMNS].values
    y = df_feat["target_aqi"].values

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)

    # Train XGBoost
    model = xgb.XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
    )
    model.fit(
        X_train,
        y_train,
        eval_set=[(X_test, y_test)],
        verbose=20,
    )

    # Evaluate
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)
    print(f"\n--- Test Metrics ---")
    print(f"MAE:  {mae:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R²:   {r2:.4f}")

    # Save model
    model_path = os.path.join(MODEL_DIR, "aqi_xgboost.joblib")
    joblib.dump(model, model_path)
    print(f"\nModel saved to {model_path}")

    # Save feature importance
    importance = dict(zip(FEATURE_COLUMNS, model.feature_importances_))
    top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:10]
    print("\nTop 10 features:")
    for feat, imp in top_features:
        print(f"  {feat}: {imp:.4f}")


if __name__ == "__main__":
    train()
