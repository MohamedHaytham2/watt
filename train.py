"""Watt: hour-ahead load forecast and waste detection on the UCI household power data.

Run: python train.py   -> writes model.joblib, results.json, hourly.csv
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "household_power_consumption.txt"

FEATURES = ["hour", "dow", "month", "how", "sin_h", "cos_h", "lag1", "lag2", "lag3",
            "lag24", "lag168", "roll24", "roll168", "med168", "std24", "min24", "max24"]


def load_hourly() -> pd.DataFrame:
    df = pd.read_csv(RAW, sep=";", na_values="?", low_memory=False,
                     usecols=["Date", "Time", "Global_active_power",
                              "Sub_metering_1", "Sub_metering_2", "Sub_metering_3"])
    idx = pd.to_datetime(df["Date"] + " " + df["Time"], format="%d/%m/%Y %H:%M:%S")
    df = df.drop(columns=["Date", "Time"]).set_index(idx).sort_index()
    for c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    hourly = df.resample("h").mean()
    hourly = hourly.dropna(subset=["Global_active_power"])
    # hours where more than half the minutes were missing are not trustworthy
    counts = df["Global_active_power"].resample("h").count()
    hourly = hourly[counts.reindex(hourly.index).fillna(0) >= 30]
    return hourly


def add_features(hourly: pd.DataFrame) -> pd.DataFrame:
    out = hourly.copy()
    out["hour"] = out.index.hour
    out["dow"] = out.index.dayofweek
    out["month"] = out.index.month
    out["how"] = out.index.dayofweek * 24 + out.index.hour
    out["sin_h"] = np.sin(2 * np.pi * out["hour"] / 24)
    out["cos_h"] = np.cos(2 * np.pi * out["hour"] / 24)
    for lag in (1, 2, 3, 24, 168):
        out[f"lag{lag}"] = out["Global_active_power"].shift(lag)
    out["roll24"] = out["Global_active_power"].shift(1).rolling(24).mean()
    out["roll168"] = out["Global_active_power"].shift(1).rolling(168).mean()
    out["med168"] = out["Global_active_power"].shift(1).rolling(168).median()
    out["std24"] = out["Global_active_power"].shift(1).rolling(24).std()
    out["min24"] = out["Global_active_power"].shift(1).rolling(24).min()
    out["max24"] = out["Global_active_power"].shift(1).rolling(24).max()
    return out.dropna()


def main() -> None:
    hourly = load_hourly()
    feat = add_features(hourly)

    test_start = pd.Timestamp("2010-01-01")
    train = feat[feat.index < test_start]
    test = feat[feat.index >= test_start]

    model = HistGradientBoostingRegressor(max_iter=500, learning_rate=0.06,
                                          max_leaf_nodes=63, early_stopping=True,
                                          validation_fraction=0.1, random_state=7)
    model.fit(train[FEATURES], train["Global_active_power"])

    pred = model.predict(test[FEATURES])
    actual = test["Global_active_power"].to_numpy()
    resid_train = train["Global_active_power"] - model.predict(train[FEATURES])
    sigma = float(np.std(resid_train))

    mae = float(mean_absolute_error(actual, pred))
    rmse = float(np.sqrt(mean_squared_error(actual, pred)))
    r2 = float(r2_score(actual, pred))
    mape = float(np.mean(np.abs((actual - pred) / np.clip(actual, 0.05, None))) * 100)

    gap = actual - pred
    flagged = gap > 3 * sigma
    avoidable = float(np.clip(gap, 0, None)[flagged].sum())  # kWh, one hour each
    total_kwh = float(actual.sum())
    flagged_kwh = float(actual[flagged].sum())

    base = test["lag168"].to_numpy()
    base_mae = float(mean_absolute_error(actual, base))
    base_r2 = float(r2_score(actual, base))

    results = {
        "baseline_lag168_mae_kw": round(base_mae, 4),
        "baseline_lag168_r2": round(base_r2, 4),
        "mae_improvement_pct": round(100 * (base_mae - mae) / base_mae, 1),
        "raw_rows": 2075259,
        "hours_used": int(len(hourly)),
        "modelled_hours": int(len(feat)),
        "train_hours": int(len(train)),
        "test_hours": int(len(test)),
        "test_period": [str(test.index.min()), str(test.index.max())],
        "mae_kw": round(mae, 4),
        "rmse_kw": round(rmse, 4),
        "r2": round(r2, 4),
        "mape_pct": round(mape, 2),
        "residual_sigma_kw": round(sigma, 4),
        "flag_threshold_kw": round(3 * sigma, 4),
        "flagged_hours": int(flagged.sum()),
        "flagged_share_pct": round(100 * flagged.mean(), 2),
        "flagged_energy_kwh": round(flagged_kwh, 1),
        "avoidable_kwh": round(avoidable, 1),
        "test_energy_kwh": round(total_kwh, 1),
        "mean_load_kw": round(float(actual.mean()), 3),
        "night_share_pct": round(100 * float(actual[test.index.hour < 6].sum() / total_kwh), 2),
    }
    (ROOT / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    joblib.dump({"model": model, "features": FEATURES, "sigma": sigma}, ROOT / "model.joblib")

    scored = pd.DataFrame({"actual_kw": actual, "pred_kw": pred, "gap_kw": gap,
                           "flag": flagged.astype(int)}, index=test.index)
    scored.index.name = "ts"
    scored.round(4).to_csv(ROOT / "scored.csv")

    keep = hourly.copy()
    keep.index.name = "ts"
    keep.round(4).to_csv(ROOT / "hourly.csv")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
