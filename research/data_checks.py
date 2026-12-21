"""Record two data facts stated in the paper in reports/data_summary.json (key "checks"):
the delay-cause minutes vs the arrival delay, and missing values among completed flights."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_parquet(ROOT / "data" / "processed" / "sample.parquet")
c = ["CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay"]
s = d[c].sum(axis=1)
late = d["ArrDelay"] >= 15
checks = {
    "late_flights": int(late.sum()),
    "late_with_cause_minutes_share": float(((s > 0) & late).sum() / late.sum()),
    "not_late_with_cause_minutes": int(((s > 0) & ~late).sum()),
    "late_cause_sum_equals_arrdelay_share": float((s[late] == d.loc[late, "ArrDelay"]).mean()),
    "missing_values": {k: int(v) for k, v in d[["DepTime", "ArrTime", "DepDelay", "TaxiOut", "TaxiIn", "CRSElapsedTime"]].isna().sum().items()},
}
p = ROOT / "reports" / "data_summary.json"
j = json.loads(p.read_text()); j["checks"] = checks; p.write_text(json.dumps(j, indent=2))
print(checks)
