"""Learning curve (sample-size justification) and grouped permutation importance of the selected model.

    python research/extra_analyses.py learning <MODEL> <SAMPLER|none> <pre|hist>
    python research/extra_analyses.py importance <MODEL> <SAMPLER|none> <pre|hist>
Writes reports/learning_curve.json and reports/feature_importance.json.
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import f1_score

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402
import run_stages as R  # noqa: E402

SIZES = [3_000, 7_500, 15_000, 22_500, 30_000, 60_000]  # D27: 160,000 dropped for run time
GROUPS_BASE = {
    "Origin airport": ["Origin", "hr_Origin_1", "hr_Origin_2"],
    "Destination airport": ["Dest", "hr_Dest_1", "hr_Dest_2"],
    "Carrier": ["Reporting_Airline", "hr_Carrier_1", "hr_Carrier_2"],
    "Flight number": ["Flight_Number_Reporting_Airline", "hr_Flight_1", "hr_Flight_2"],
    "Route delay rates": ["hr_Route_1", "hr_Route_2"],
    "Origin-by-hour delay rates": ["hr_OriginHour_1", "hr_OriginHour_2"],
    "Scheduled departure time": ["CRSDepTime", "DepHourBin"],
    "Scheduled arrival time": ["CRSArrTime"],
    "Season (month, day of year)": ["Month", "DayOfYear"],
    "Day of week": ["DayOfWeek"],
    "Distance and scheduled block time": ["Distance", "CRSElapsedTime"],
}


def tuned_params(model: str, sampler: str, split: int, stage: str, feat_tag: str = "H") -> dict:
    r = pd.DataFrame([json.loads(x) for x in (C.REPORTS / f"{stage}_runs.jsonl").read_text().splitlines()])
    q = r[(r["model"] == model) & (r["sampler"] == sampler) & (r["split"] == split)]
    if stage == "stage3":
        q = q[q["key"].str.contains(f"/{feat_tag}/")]
    return {f"clf__{k}": v for k, v in q.iloc[0]["params"].items()}


def features_for(kind: str) -> list[str]:
    return C.PRE_FEATURES + (C.HIST_FEATURES if kind == "hist" else [])


def stage_of(kind: str) -> tuple[str, str]:
    """pre: Stage 2 model on schedule inputs; pre3: Stage 3 model on schedule inputs; hist: Stage 3 with rates."""
    return {"pre": ("stage2", "P"), "pre3": ("stage3", "P"), "hist": ("stage3", "H")}[kind]


def lc_job(df, sp, n, model, sampler, kind, stage):
    seed = C.SEED + sp["split"]
    tr = C.draw_train(df, sp["train_periods"], n, seed)
    te = df[df["period"] == sp["test_period"]]
    if kind == "hist":
        tr, te = C.add_history(df[df["period"].isin(sp["train_periods"])], tr, te)
    feats = features_for(kind)
    enc = C.Encoder(feats).fit(tr)
    pipe, _ = C.make_pipeline(model, None if sampler == "none" else sampler, seed)
    pipe.set_params(**tuned_params(model, sampler, sp["split"], stage[0], stage[1]))
    t0 = time.time()
    pipe.fit(enc.transform(tr), tr["DelayClass"].to_numpy())
    secs = time.time() - t0
    m, _ = C.evaluate(pipe, enc.transform(te), te["DelayClass"].to_numpy())
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return {"split": sp["split"], "n_train": int(len(tr)), "fit_seconds": secs, "max_rss_mb": rss, **m}


def learning(model, sampler, kind):
    df = C.load_sample()
    stage, tag = stage_of(kind)
    sizes = [s for s in SIZES if not (model == "SVC" and s > 30_000)]
    jobs = [(df, sp, n, model, sampler, kind, (stage, tag)) for sp in C.rolling_splits(df) for n in sizes]
    res = Parallel(n_jobs=int(os.environ.get("N_JOBS", "4")))(delayed(lc_job)(*j) for j in jobs)
    out = pd.DataFrame(res)
    summ = []
    for n, g in out.groupby("n_train"):
        summ.append({"n_train": int(n), "n_splits": int(len(g)), "f1_macro_mean": float(g["f1_macro"].mean()),
                     "f1_macro_sd": float(g["f1_macro"].std(ddof=1)), "accuracy_mean": float(g["accuracy"].mean()),
                     "mcc_mean": float(g["mcc"].mean()), "fit_seconds_mean": float(g["fit_seconds"].mean()),
                     "max_rss_mb": float(g["max_rss_mb"].max())})
    C.save_json({"model": model, "sampler": sampler, "features": kind, "note": "hyperparameters fixed at the values tuned in the stage for that split; test months fixed",
                 "summary": summ, "runs": res}, "learning_curve.json")
    print(pd.DataFrame(summ).round(4).to_string())


def imp_job(df, sp, model, sampler, kind, stage, groups, repeats=5):
    seed = C.SEED + sp["split"]
    fit_periods, val_period = sp["train_periods"][:-1], sp["train_periods"][-1]
    tr = C.draw_train(df, fit_periods, C.TRAIN_ROWS, seed)
    va = df[df["period"] == val_period]
    if kind == "hist":
        tr, va = C.add_history(df[df["period"].isin(fit_periods)], tr, va)
    feats = features_for(kind)
    enc = C.Encoder(feats).fit(tr)
    pipe, _ = C.make_pipeline(model, None if sampler == "none" else sampler, seed)
    pipe.set_params(**tuned_params(model, sampler, sp["split"], stage[0], stage[1]))
    Xtr = enc.transform(tr)
    ytr = tr["DelayClass"].to_numpy()
    if model == "SVC" and len(ytr) > C.SVC_ROWS:
        keep = np.random.default_rng(seed).choice(len(ytr), C.SVC_ROWS, replace=False)
        Xtr, ytr = Xtr[keep], ytr[keep]
    pipe.fit(Xtr, ytr)
    Xva, yva = enc.transform(va), va["DelayClass"].to_numpy()
    base = f1_score(yva, pipe.predict(Xva), average="macro")
    rng = np.random.default_rng(seed)
    out = {}
    for g, cols in groups.items():
        idx = [feats.index(c) for c in cols if c in feats]
        if not idx:
            continue
        drops = []
        for _ in range(repeats):
            Xp = Xva.copy()
            perm = rng.permutation(len(yva))
            Xp[:, idx] = Xva[perm][:, idx]  # permute the group's columns together (same row order)
            drops.append(base - f1_score(yva, pipe.predict(Xp), average="macro"))
        out[g] = float(np.mean(drops))
    return {"split": sp["split"], "validation_period": val_period, "base_f1_macro": float(base), "drop": out}


def importance(model, sampler, kind):
    df = C.load_sample()
    stage, tag = stage_of(kind)
    res = Parallel(n_jobs=int(os.environ.get("N_JOBS", "4")))(
        delayed(imp_job)(df, sp, model, sampler, kind, (stage, tag), GROUPS_BASE) for sp in C.rolling_splits(df))
    D = pd.DataFrame([r["drop"] for r in res])
    rank = [{"group": g, "members": GROUPS_BASE[g], "mean_drop": float(D[g].mean()), "sd_drop": float(D[g].std(ddof=1))}
            for g in D.columns]
    rank.sort(key=lambda x: -x["mean_drop"])
    C.save_json({"model": model, "sampler": sampler, "features": kind,
                 "method": "grouped permutation importance, drop in macro-F1, 5 repeats, fitted on the first seven months of each training window and scored on the eighth",
                 "ranking": rank, "runs": res}, "feature_importance.json")
    print(pd.DataFrame(rank)[["group", "mean_drop", "sd_drop"]].round(4).to_string())


if __name__ == "__main__":
    what, model, sampler, kind = sys.argv[1:5]
    (learning if what == "learning" else importance)(model, sampler, kind)
