"""Sensitivity check from the published tables only (no microdata needed).

Refits the trend model with and without the 2006 survey, whose belonging share is unusually high.
Run from the repository root:  python3 code/sensitivity.py
"""
import pandas as pd

from analysis import DIMS, TABLES, TARGET, trend_forecast

waves = pd.read_csv(TABLES / "by_wave.csv")
rows = [{"dimension": d,
         "trend_2036_all_surveys": trend_forecast(waves, d, TARGET),
         "trend_2036_without_2006": trend_forecast(waves[waves["year"] != 2006], d, TARGET)}
        for d in DIMS]
out = pd.DataFrame(rows)
out.to_csv(TABLES / "sensitivity_trend_no2006.csv", index=False)
print(out.round(1).to_string(index=False))
