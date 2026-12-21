"""Aggregate the stage runs into the result files used by the paper. Rerun after any stage finishes.

    python research/analyze.py stage1|stage2|stage3|stage4|all
Reads reports/stage*_runs.jsonl and reports/predictions/; writes reports/stage*_*.json.
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __import__("os").path.dirname(__file__))
import common as C  # noqa: E402

METRICS = ["accuracy", "f1_macro", "f1_weighted", "mcc", "roc_auc"]

# Baseline paper, Tables 3-8 (p. 10): accuracy, F1, MCC, ROC-AUC on its hold-out test set.
BASELINE = {
    ("RF", "ROS"): (0.90, 0.91, 0.74, 0.87), ("RF", "SMOTE"): (0.87, 0.88, 0.68, 0.87), ("RF", "ADASYN"): (0.87, 0.88, 0.68, 0.86),
    ("DT", "ROS"): (0.89, 0.89, 0.70, 0.85), ("DT", "SMOTE"): (0.90, 0.91, 0.74, 0.87), ("DT", "ADASYN"): (0.85, 0.86, 0.65, 0.86),
    ("NB", "ROS"): (0.88, 0.89, 0.70, 0.86), ("NB", "SMOTE"): (0.89, 0.89, 0.71, 0.86), ("NB", "ADASYN"): (0.87, 0.88, 0.68, 0.86),
    ("KNN", "ROS"): (0.54, 0.59, 0.11, 0.56), ("KNN", "SMOTE"): (0.51, 0.57, 0.12, 0.57), ("KNN", "ADASYN"): (0.50, 0.56, 0.10, 0.56),
    ("LR", "ROS"): (0.87, 0.87, 0.67, 0.85), ("LR", "SMOTE"): (0.86, 0.87, 0.66, 0.85), ("LR", "ADASYN"): (0.88, 0.88, 0.69, 0.86),
    ("SVC", "ROS"): (0.87, 0.88, 0.70, 0.89), ("SVC", "SMOTE"): (0.88, 0.89, 0.71, 0.87), ("SVC", "ADASYN"): (0.89, 0.91, 0.73, 0.89),
}


def runs(stage: str) -> pd.DataFrame:
    path = C.REPORTS / f"{stage}_runs.jsonl"
    return pd.DataFrame([json.loads(x) for x in path.read_text().splitlines() if x.strip()])


def pred(stage: str, key: str) -> pd.DataFrame:
    return pd.read_parquet(C.PRED_DIR / stage / f"{key.replace('/', '_')}.parquet")


def agg(df: pd.DataFrame, keys: list[str], extra=("train_f1_macro", "fit_seconds")) -> list[dict]:
    out = []
    for k, g in df.groupby(keys, sort=False):
        k = k if isinstance(k, tuple) else (k,)
        rec = dict(zip(keys, k))
        rec["n_splits"] = int(len(g))
        for m in list(METRICS) + list(extra) + [f"recall_class{c}" for c in range(3)] + [f"f1_class{c}" for c in range(3)]:
            if m in g:
                rec[f"{m}_mean"] = float(g[m].mean())
                rec[f"{m}_sd"] = float(g[m].std(ddof=1)) if len(g) > 1 else 0.0
        out.append(rec)
    return out


def paired(stage_a: str, key_a: str, stage_b: str, key_b: str, splits: list[int], ra: pd.DataFrame, rb: pd.DataFrame) -> dict:
    """Per-split macro-F1 differences (a - b), wins, and the day-block bootstrap of the pooled difference."""
    diffs, ya, pa, pb, days = [], [], [], [], []
    for s in splits:
        fa = ra.loc[ra["key"] == f"{key_a}/s{s}", "f1_macro"].iloc[0]
        fb = rb.loc[rb["key"] == f"{key_b}/s{s}", "f1_macro"].iloc[0]
        diffs.append(fa - fb)
        A, B = pred(stage_a, f"{key_a}/s{s}"), pred(stage_b, f"{key_b}/s{s}")
        assert (A["row"].to_numpy() == B["row"].to_numpy()).all()
        ya.append(A["y"].to_numpy()); pa.append(A["pred"].to_numpy()); pb.append(B["pred"].to_numpy()); days.append(A["day"].to_numpy())
    boot = C.day_bootstrap_diff(np.concatenate(days), np.concatenate(ya), np.concatenate(pa), np.concatenate(pb))
    return {"a": f"{stage_a}:{key_a}", "b": f"{stage_b}:{key_b}", "per_split_diff": [float(d) for d in diffs],
            "mean_diff": float(np.mean(diffs)), "sd_diff": float(np.std(diffs, ddof=1)),
            "wins": int(sum(d > 0 for d in diffs)), "n_splits": len(diffs), "pooled_bootstrap": boot}


def stage1() -> None:
    r = runs("stage1")
    rows = agg(r, ["features", "model", "sampler"])
    for rec in rows:
        b = BASELINE.get((rec["model"], rec["sampler"]))
        rec["baseline_reported"] = dict(zip(["accuracy", "f1", "mcc", "roc_auc"], b)) if b else None
    C.save_json({"protocol": "random stratified 80/20 on 37,500 pooled flights, 5 seeds", "rows": rows}, "stage1_reproduction.json")
    print(pd.DataFrame(rows)[["features", "model", "sampler", "accuracy_mean", "f1_weighted_mean", "f1_macro_mean", "mcc_mean", "roc_auc_mean"]].round(3).to_string())


def subgroups(stage: str, key: str, splits: list[int], df: pd.DataFrame) -> dict:
    P = pd.concat([pred(stage, f"{key}/s{s}").assign(split=s) for s in splits])
    meta = df.set_index("row").loc[P["row"], ["Reporting_Airline", "Origin", "period"]].reset_index(drop=True)
    P = pd.concat([P.reset_index(drop=True), meta], axis=1)
    traffic = df.groupby("Origin").size()
    tert = pd.qcut(traffic.rank(method="first"), 3, labels=["small", "medium", "large"])
    P["origin_size"] = P["Origin"].map(tert)

    def f1m(g):
        return float(C.f1_score(g["y"], g["pred"], average="macro", labels=C.CLASSES, zero_division=0))
    conf = pd.crosstab(P["y"], P["pred"]).reindex(index=[0, 1, 2], columns=[0, 1, 2], fill_value=0)
    top_car = P["Reporting_Airline"].value_counts().index[:10]
    return {
        "confusion_rows_true_cols_pred": conf.to_numpy().tolist(),
        "by_test_month": {k: f1m(g) for k, g in P.groupby("period")},
        "by_origin_size": {str(k): {"f1_macro": f1m(g), "n": int(len(g))} for k, g in P.groupby("origin_size", observed=True)},
        "by_carrier": {k: {"f1_macro": f1m(g), "n": int(len(g))} for k, g in P[P["Reporting_Airline"].isin(top_car)].groupby("Reporting_Airline")},
        "by_true_class_recall": {int(c): float((g["pred"] == c).mean()) for c, g in P.groupby("y")},
    }


def stage2() -> None:
    r = runs("stage2")
    r["config"] = r["model"] + "/" + r["sampler"]
    rows = agg(r, ["model", "sampler"])
    ref = pd.DataFrame(json.loads((C.REPORTS / "stage2_reference_baselines.json").read_text()))
    ref_rows = agg(ref, ["model"], extra=())
    best = max(rows, key=lambda x: x["f1_macro_mean"])
    sel = {"model": best["model"], "sampler": best["sampler"], "f1_macro_mean": best["f1_macro_mean"],
           "f1_macro_sd": best["f1_macro_sd"], "rule": "highest mean macro-F1 over the six rolling-origin splits"}
    C.save_json(sel, "stage2_selected.json")
    splits = sorted(r["split"].unique())
    key_sel = f"{sel['model']}/{sel['sampler']}"
    comps = []
    for m in C.MODELS if False else ["DT", "RF", "SVC", "LR", "KNN", "NB"]:
        if m == sel["model"]:
            continue
        mb = max((x for x in rows if x["model"] == m), key=lambda x: x["f1_macro_mean"])
        comps.append(paired("stage2", key_sel, "stage2", f"{m}/{mb['sampler']}", splits, r, r))
    rr = pd.DataFrame(json.loads((C.REPORTS / "stage2_reference_baselines.json").read_text()))
    rr["key"] = rr["model"].map({"Majority class": "MAJ/none", "Departure-hour rule": "HOUR/none"}) + "/s" + rr["split"].astype(str)
    for name, k in [("Majority class", "MAJ/none"), ("Departure-hour rule", "HOUR/none")]:
        comps.append(paired("stage2", key_sel, "stage2", k, splits, r, rr))
    # best sampler per model, and resampling vs none for each model
    samp = {}
    for m in ["DT", "RF", "SVC", "LR", "KNN", "NB"]:
        samp[m] = {x["sampler"]: (x["f1_macro_mean"], x["f1_macro_sd"]) for x in rows if x["model"] == m}
    df = C.load_sample(); df["row"] = np.arange(len(df))
    out = {"protocol": "rolling origin, 6 test months 2021-07..2022-10, 8-month training windows, 30,000 training rows",
           "rows": rows, "reference": ref_rows, "selected": sel, "paired_vs_selected": comps, "sampler_effect": samp,
           "subgroups_selected": subgroups("stage2", key_sel, splits, df),
           "test_periods": sorted(r["test_period"].unique())}
    C.save_json(out, "stage2_comparison.json")
    print(pd.DataFrame(rows)[["model", "sampler", "f1_macro_mean", "f1_macro_sd", "accuracy_mean", "mcc_mean", "roc_auc_mean", "train_f1_macro_mean"]].round(3).to_string())
    print(pd.DataFrame(ref_rows)[["model", "f1_macro_mean", "accuracy_mean"]].round(3))
    print("selected", sel)


def stage3() -> None:
    r3 = runs("stage3")
    r2 = runs("stage2")
    sel = json.loads((C.REPORTS / "stage2_selected.json").read_text())
    r3["config"] = r3["key"].str.rsplit("/", n=1).str[0]
    rows = agg(r3, ["config", "model", "sampler", "features"])
    splits = sorted(r3["split"].unique())
    base_key = f"{sel['model']}/{sel['sampler']}"
    base_sd = sel["f1_macro_sd"]
    tests = []
    for rec in rows:
        p = paired("stage3", rec["config"], "stage2", base_key, splits, r3, r2)
        crit_a = p["mean_diff"] > base_sd
        crit_b = p["pooled_bootstrap"]["ci_low"] > 0 or p["pooled_bootstrap"]["ci_high"] < 0
        p.update({"config": rec["config"], "criterion_a_mean_gain_exceeds_sd": bool(crit_a),
                  "criterion_b_ci_excludes_zero": bool(crit_b), "better_by_rule": bool(crit_a and crit_b and p["mean_diff"] > 0),
                  "stage2_sd": base_sd})
        tests.append(p)
    primary = max(rows, key=lambda x: x["f1_macro_mean"])
    out = {"rule": "D16", "stage2_selected": sel, "rows": rows, "tests": tests, "primary_config": primary["config"]}
    df = C.load_sample(); df["row"] = np.arange(len(df))
    out["subgroups_primary"] = subgroups("stage3", primary["config"], splits, df)
    C.save_json(out, "stage3_improvement.json")
    print(pd.DataFrame(rows)[["config", "features", "f1_macro_mean", "f1_macro_sd", "accuracy_mean", "mcc_mean", "roc_auc_mean", "train_f1_macro_mean"]].round(3).to_string())
    for t in tests:
        print(t["config"], round(t["mean_diff"], 4), t["wins"], {k: round(v, 4) for k, v in t["pooled_bootstrap"].items() if k.startswith(("diff", "ci"))}, t["better_by_rule"])


def stage4() -> None:
    r4 = runs("stage4")
    r1 = runs("stage1")
    r2 = runs("stage2")
    r1 = r1[(r1["model"] == "RF") & (r1["sampler"] == "ROS")]
    r2 = r2[(r2["model"] == "RF") & (r2["sampler"] == "ROS")].assign(features="L4 pre-departure schedule only")
    allr = pd.concat([r4, r1, r2], ignore_index=True)
    rows = agg(allr, ["features", "split_kind"])
    rows.sort(key=lambda x: (x["split_kind"], x["features"]))
    C.save_json({"model": "RF + ROS (baseline's best configuration)", "rows": rows}, "stage4_ladder.json")
    print(pd.DataFrame(rows)[["features", "split_kind", "n_splits", "accuracy_mean", "accuracy_sd", "f1_macro_mean", "f1_macro_sd", "mcc_mean"]].round(3).to_string())


if __name__ == "__main__":
    w = sys.argv[1]
    outputs = {"stage1": "stage1_reproduction.json", "stage2": "stage2_comparison.json", "stage3": "stage3_improvement.json", "stage4": "stage4_ladder.json"}
    for name, fn in [("stage1", stage1), ("stage2", stage2), ("stage3", stage3), ("stage4", stage4)]:
        if w == name:
            fn()
        elif w == "all":
            out, src = C.REPORTS / outputs[name], C.REPORTS / f"{name}_runs.jsonl"
            if out.exists() and out.stat().st_mtime > src.stat().st_mtime:
                print(f"{name}: up to date, skipped")
            else:
                fn()
