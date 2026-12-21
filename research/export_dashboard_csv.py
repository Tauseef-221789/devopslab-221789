"""Write dataset/flight_delay_results.csv (served by the PHP API and the dashboard) from this study's results.

    python research/export_dashboard_csv.py

Keeps the schema the API expects (36 rows: 18 `paper_style`, 18 `pre_departure`) but fills it with measured values:
- paper_style   = Stage 1, the baseline's inputs as listed (L0), random stratified 80/20 split, 5 seeds.
- pre_departure = Stage 2, schedule-only inputs, rolling-origin time-ordered split, 6 test months.
Column meaning in this version (documented in dataset/README.md):
- cv_accuracy, cv_accuracy_std, cv_f1_macro, cv_mcc, cv_roc_auc: mean (and SD) of the held-out test metric over the
  repeated splits (5 seeds or 6 test months);
- test_accuracy, test_precision_macro, test_recall_macro, test_f1_macro, test_f1_weighted, test_mcc: computed once on
  all test flights of all splits pooled (from the saved predictions); test_roc_auc: mean over splits (scores not saved);
- train_rows: flights the model was fitted on; seconds: mean fit time including the inner grid search.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, matthews_corrcoef, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"
OUT = ROOT / "dataset" / "flight_delay_results.csv"
MODELS = [("RF", "Random Forest"), ("DT", "Decision Tree"), ("SVC", "SVC"), ("LR", "Logistic Regression"),
          ("KNN", "KNN"), ("NB", "Naive Bayes")]
SAMPLERS = [("ROS", "RandomOverSampler"), ("SMOTE", "SMOTE"), ("ADASYN", "ADASYN")]
LAB = [0, 1, 2]


def runs(stage):
    return pd.DataFrame([json.loads(x) for x in (REP / f"{stage}_runs.jsonl").read_text().splitlines() if x.strip()])


def pooled(stage, keys):
    P = pd.concat([pd.read_parquet(REP / "predictions" / stage / f"{k.replace('/', '_')}.parquet") for k in keys])
    y, p = P["y"].to_numpy(), P["pred"].to_numpy()
    return {"test_accuracy": accuracy_score(y, p),
            "test_precision_macro": precision_score(y, p, average="macro", labels=LAB, zero_division=0),
            "test_recall_macro": recall_score(y, p, average="macro", labels=LAB, zero_division=0),
            "test_f1_macro": f1_score(y, p, average="macro", labels=LAB, zero_division=0),
            "test_f1_weighted": f1_score(y, p, average="weighted", labels=LAB, zero_division=0),
            "test_mcc": matthews_corrcoef(y, p)}


def rows_for(setting, stage, df):
    out = []
    for m, mname in MODELS:
        for s, sname in SAMPLERS:
            g = df[(df["model"] == m) & (df["sampler"] == s)]
            assert len(g) in (5, 6), (stage, m, s, len(g))
            rec = {"Setting": setting, "Model": mname, "Sampler": sname, "train_rows": int(round(g["n_train"].mean())),
                   "cv_accuracy": g["accuracy"].mean(), "cv_accuracy_std": g["accuracy"].std(ddof=1),
                   "cv_f1_macro": g["f1_macro"].mean(), "cv_mcc": g["mcc"].mean(), "cv_roc_auc": g["roc_auc"].mean()}
            rec.update(pooled(stage, g["key"].tolist()))
            rec["test_roc_auc"] = g["roc_auc"].mean()
            rec["seconds"] = g["fit_seconds"].mean()
            out.append(rec)
    return out


def main():
    s1 = runs("stage1")
    s1 = s1[s1["features"].str.startswith("L0")]
    s2 = runs("stage2")
    rows = rows_for("paper_style", "stage1", s1) + rows_for("pre_departure", "stage2", s2)
    cols = ["Setting", "Model", "Sampler", "train_rows", "cv_accuracy", "cv_accuracy_std", "cv_f1_macro", "cv_mcc",
            "cv_roc_auc", "test_accuracy", "test_precision_macro", "test_recall_macro", "test_f1_macro",
            "test_f1_weighted", "test_mcc", "test_roc_auc", "seconds"]
    df = pd.DataFrame(rows)[cols]
    for c in cols[4:-1]:
        df[c] = df[c].map(lambda v: f"{v:.3f}")
    df["seconds"] = df["seconds"].map(lambda v: f"{v:.1f}")
    df.to_csv(OUT, index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
