"""Shared feature engineering for AQI prediction and source identification."""

import pandas as pd
import numpy as np


def create_aqi_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create time-series features for AQI prediction.
    Expects columns: timestamp, aqi, temperature, humidity, wind_speed
    Returns DataFrame with engineered features (rows with NaN from lags are dropped).
    """
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    # Time features
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Cyclical encoding for hour
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)

    # Lag features
    for lag in [1, 3, 6, 12, 24]:
        df[f"aqi_lag_{lag}"] = df["aqi"].shift(lag)

    # Rolling averages
    for window in [6, 12, 24]:
        df[f"aqi_rolling_mean_{window}"] = df["aqi"].rolling(window=window).mean()
        df[f"aqi_rolling_std_{window}"] = df["aqi"].rolling(window=window).std()

    # AQI rate of change
    df["aqi_diff_1"] = df["aqi"].diff(1)
    df["aqi_diff_6"] = df["aqi"].diff(6)

    # Weather interactions
    df["temp_x_wind"] = df["temperature"] * df["wind_speed"]
    df["humidity_x_wind"] = df["humidity"] * df["wind_speed"]

    # Drop rows with NaN from lag/rolling operations
    df = df.dropna().reset_index(drop=True)

    return df


FEATURE_COLUMNS = [
    "temperature",
    "humidity",
    "wind_speed",
    "hour",
    "day_of_week",
    "is_weekend",
    "hour_sin",
    "hour_cos",
    "aqi_lag_1",
    "aqi_lag_3",
    "aqi_lag_6",
    "aqi_lag_12",
    "aqi_lag_24",
    "aqi_rolling_mean_6",
    "aqi_rolling_mean_12",
    "aqi_rolling_mean_24",
    "aqi_rolling_std_6",
    "aqi_rolling_std_12",
    "aqi_rolling_std_24",
    "aqi_diff_1",
    "aqi_diff_6",
    "temp_x_wind",
    "humidity_x_wind",
]

SOURCE_FEATURE_COLUMNS = ["aqi_delta", "hour", "traffic_index", "wind_direction"]
SOURCE_LABELS = ["traffic", "dust", "burning"]
