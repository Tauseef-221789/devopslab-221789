"""Build the working sample from the raw BTS monthly files.

Usage (from the repository root):
    python research/prepare_data.py            # reads data/raw/*.zip, writes data/processed/
Outputs:
    data/processed/sample.parquet      400,000 completed flights (20,000 per month), all study columns
    reports/data_summary.json          full-month counts, exclusions and class shares (before sampling)
Decisions: reports/decisions.md D2-D5, D19.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
PER_MONTH = 20_000
SEED = 2026
MONTHS = [(y, m) for y in range(2018, 2023) for m in (1, 4, 7, 10)]

USECOLS = [
    "Year", "Month", "DayofMonth", "DayOfWeek", "FlightDate", "Reporting_Airline", "Tail_Number",
    "Flight_Number_Reporting_Airline", "Origin", "Dest", "CRSDepTime", "DepTime", "DepDelay",
    "TaxiOut", "TaxiIn", "CRSArrTime", "ArrTime", "ArrDelay", "Cancelled", "Diverted",
    "CRSElapsedTime", "Distance", "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay",
    "LateAircraftDelay",
]


def delay_class(arr_delay: pd.Series) -> pd.Series:
    """Baseline Table 2: small < 15, medium 15-44, large >= 45 minutes (0, 1, 2)."""
    return pd.Series(np.select([arr_delay < 15, arr_delay < 45], [0, 1], 2), index=arr_delay.index).astype("int8")


def load_month(year: int, month: int) -> pd.DataFrame:
    path = RAW / f"{year}_{month}.zip"
    with zipfile.ZipFile(path) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(name) as fh:
            df = pd.read_csv(fh, usecols=USECOLS, low_memory=False)
    return df


def add_prev_flight_delay(df: pd.DataFrame) -> pd.DataFrame:
    """D19: arrival delay of the same aircraft's previous scheduled flight on the same day (0 if none)."""
    df = df.sort_values(["Tail_Number", "FlightDate", "CRSDepTime"], kind="mergesort")
    prev = df.groupby(["Tail_Number", "FlightDate"], sort=False)["ArrDelay"].shift(1)
    df["PrevFlightDelay"] = prev.fillna(0.0)
    df.loc[df["Tail_Number"].isna(), "PrevFlightDelay"] = 0.0
    return df


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    parts, summary = [], {"per_month": [], "per_month_sample": PER_MONTH, "seed": SEED}
    for year, month in MONTHS:
        df = load_month(year, month)
        n_all = len(df)
        df = add_prev_flight_delay(df)
        cancelled = int((df["Cancelled"] == 1).sum())
        diverted = int((df["Diverted"] == 1).sum())
        df = df[(df["Cancelled"] == 0) & (df["Diverted"] == 0) & df["ArrDelay"].notna()].copy()
        df["DelayClass"] = delay_class(df["ArrDelay"])
        shares = df["DelayClass"].value_counts(normalize=True).sort_index().round(4).tolist()
        idx = rng.choice(len(df), size=min(PER_MONTH, len(df)), replace=False)
        smp = df.iloc[np.sort(idx)].copy()
        smp["period"] = f"{year}-{month:02d}"
        parts.append(smp)
        summary["per_month"].append({
            "period": f"{year}-{month:02d}", "rows_raw": n_all, "cancelled": cancelled,
            "diverted": diverted, "completed": int(len(df)), "class_share_full": shares,
            "carriers": int(df["Reporting_Airline"].nunique()), "airports": int(df["Origin"].nunique()),
        })
        print(year, month, n_all, len(df), shares, flush=True)
    data = pd.concat(parts, ignore_index=True)
    for col in ["CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay"]:
        data[col] = data[col].fillna(0.0)  # BTS leaves cause minutes empty when ArrDelay < 15
    data["FlightDate"] = pd.to_datetime(data["FlightDate"])
    data["DayOfYear"] = data["FlightDate"].dt.day_of_year.astype("int16")
    data["DepHourBin"] = (data["CRSDepTime"] // 100).clip(0, 23).floordiv(4).astype("int8")  # 6 four-hour bins
    data = data.drop(columns=["Cancelled", "Diverted"])
    data.to_parquet(OUT / "sample.parquet", index=False)
    totals = {k: int(sum(p[k] for p in summary["per_month"])) for k in ("rows_raw", "cancelled", "diverted", "completed")}
    summary.update(totals)
    summary["sample_rows"] = int(len(data))
    summary["sample_class_counts"] = data["DelayClass"].value_counts().sort_index().astype(int).tolist()
    summary["sample_class_share"] = data["DelayClass"].value_counts(normalize=True).sort_index().round(4).tolist()
    summary["sample_carriers"] = int(data["Reporting_Airline"].nunique())
    summary["sample_airports"] = int(pd.concat([data["Origin"], data["Dest"]]).nunique())
    summary["sample_days"] = int(data["FlightDate"].nunique())
    summary["sample_tails"] = int(data["Tail_Number"].nunique())
    (REPORTS / "data_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "per_month"}, indent=2))


if __name__ == "__main__":
    main()
