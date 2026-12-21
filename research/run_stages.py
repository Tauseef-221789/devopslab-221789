"""Run the four experimental stages (reports/decisions.md). Checkpointed: rerunning skips finished jobs.

    python research/run_stages.py stage1   # reproduction of the baseline (random stratified 80/20, 5 seeds)
    python research/run_stages.py stage2   # pre-departure model comparison + reference baselines (rolling origin, 6 splits)
    python research/run_stages.py stage3   # improvement experiment (historical delay rates, gradient boosting)
    python research/run_stages.py stage4   # leakage ladder (both split types)
Writes reports/stage<N>_runs.jsonl (one line per fitted configuration and split) and
reports/predictions/stage<N>/<config>__<split>.parquet (test predictions).
"""
from __future__ import annotations

import json
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402

C.MODELS["RF"] = (lambda s: C.RandomForestClassifier(n_estimators=200, n_jobs=1, random_state=s), {"clf__max_depth": [16, None]})
C.MODELS["KNN"] = (lambda s: C.KNeighborsClassifier(n_jobs=1), {"clf__n_neighbors": [5, 15, 31]})
C.MODELS["HGB"] = (lambda s: HistGradientBoostingClassifier(class_weight="balanced", max_iter=300, random_state=s),
                   {"clf__learning_rate": [0.05, 0.1]})
N_JOBS = int(os.environ.get("N_JOBS", "4"))
SAMPLER_LIST = ["ROS", "SMOTE", "ADASYN"]
BASE_MODELS = ["DT", "RF", "SVC", "LR", "KNN", "NB"]


def done_keys(path) -> set:
    if not path.exists():
        return set()
    return {json.loads(line)["key"] for line in path.read_text().splitlines() if line.strip()}


def append(path, rec: dict) -> None:
    with open(path, "a") as fh:
        fh.write(json.dumps(rec, default=float) + "\n")


def save_pred(stage: str, key: str, test: pd.DataFrame, pred: np.ndarray) -> None:
    d = C.PRED_DIR / stage
    d.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"row": test["row"].to_numpy(), "day": test["day"].to_numpy(), "y": test["DelayClass"].to_numpy(),
                  "pred": pred.astype("int8")}).to_parquet(d / f"{key.replace('/', '_')}.parquet", index=False)


def job(stage, key, model, sampler, feats, train, test, seed, cv_kind, extra):
    enc = C.Encoder(feats).fit(train)
    Xtr, Xte = enc.transform(train), enc.transform(test)
    ytr, yte = train["DelayClass"].to_numpy(), test["DelayClass"].to_numpy()
    cv = C.time_cv(train) if cv_kind == "time" else None
    pipe, best, secs, fit_idx = C.fit_tuned(model, sampler, Xtr, ytr, seed, cv)
    m, pred = C.evaluate(pipe, Xte, yte)
    tr_m, _ = C.evaluate(pipe, Xtr[fit_idx], ytr[fit_idx])  # rows the model was actually fitted on
    save_pred(stage, key, test, pred)
    rec = {"key": key, "stage": stage, "model": model, "sampler": sampler or "none", "params": best,
           "fit_seconds": secs, "n_train": int(len(fit_idx)), "n_test": int(len(test)), **extra, **m,
           "train_f1_macro": tr_m["f1_macro"], "train_accuracy": tr_m["accuracy"]}
    return rec


def run_jobs(stage: str, jobs: list[tuple]) -> None:
    out = C.REPORTS / f"{stage}_runs.jsonl"
    have = done_keys(out)
    todo = [j for j in jobs if j[1] not in have]
    print(f"{stage}: {len(jobs)} jobs, {len(todo)} to run", flush=True)
    # SVC first so the long jobs start early
    todo.sort(key=lambda j: 0 if j[2] == "SVC" else 1)
    t0 = time.time()
    for rec in Parallel(n_jobs=N_JOBS, return_as="generator_unordered")(delayed(job)(*j) for j in todo):
        append(out, rec)
        print(f"[{time.time() - t0:7.0f}s] {rec['key']} f1m={rec['f1_macro']:.3f} acc={rec['accuracy']:.3f} "
              f"({rec['fit_seconds']:.0f}s)", flush=True)


def random_splits(df: pd.DataFrame, n: int = 5):
    for r in range(n):
        seed = C.SEED + r
        pool = df.sample(37_500, random_state=seed)
        tr, te = train_test_split(pool, test_size=0.2, stratify=pool["DelayClass"], random_state=seed)
        yield r, seed, tr, te


def time_splits(df: pd.DataFrame):
    for sp in C.rolling_splits(df):
        seed = C.SEED + sp["split"]
        tr = C.draw_train(df, sp["train_periods"], C.TRAIN_ROWS, seed)
        te = df[df["period"] == sp["test_period"]]
        yield sp, seed, tr, te


def stage1(df):
    jobs = []
    for lname in ["L0 baseline inputs as listed", "L1 minus arrival delay"]:
        for r, seed, tr, te in random_splits(df):
            for m in BASE_MODELS:
                for s in SAMPLER_LIST:
                    key = f"{lname[:2]}/{m}/{s}/r{r}"
                    jobs.append(("stage1", key, m, s, C.LADDER[lname], tr, te, seed, "strat",
                                 {"features": lname, "split": r, "split_kind": "random"}))
    run_jobs("stage1", jobs)


def stage2(df):
    jobs = []
    for sp, seed, tr, te in time_splits(df):
        extra = {"features": "pre-departure", "split": sp["split"], "test_period": sp["test_period"], "split_kind": "time"}
        for m in BASE_MODELS:
            for s in SAMPLER_LIST + [None]:
                key = f"{m}/{s or 'none'}/s{sp['split']}"
                jobs.append(("stage2", key, m, s, C.PRE_FEATURES, tr, te, seed, "time", extra))
    run_jobs("stage2", jobs)
    reference_baselines(df)


def reference_baselines(df):
    rows = []
    for sp, seed, tr, te in time_splits(df):
        y = te["DelayClass"].to_numpy()
        maj = np.bincount(tr["DelayClass"], minlength=3).argmax()
        pred = np.full(len(y), maj)
        score = np.tile(np.bincount(tr["DelayClass"], minlength=3) / len(tr), (len(y), 1))
        rows.append({"model": "Majority class", "split": sp["split"], **C.metrics(y, pred, score)})
        save_pred("stage2", f"MAJ/none/s{sp['split']}", te, pred)
        # one-feature rule: class with the highest lift (share / overall share) in the scheduled departure hour
        prior = np.bincount(tr["DelayClass"], minlength=3) / len(tr)
        hour = tr["CRSDepTime"] // 100
        tab = pd.crosstab(hour, tr["DelayClass"], normalize="index").reindex(columns=[0, 1, 2], fill_value=0)
        lift = tab / prior
        rule = lift.idxmax(axis=1)
        h = te["CRSDepTime"] // 100
        pred = h.map(rule).fillna(maj).to_numpy().astype(int)
        score = tab.reindex(h).fillna(0).to_numpy()
        rows.append({"model": "Departure-hour rule", "split": sp["split"], **C.metrics(y, pred, score)})
        save_pred("stage2", f"HOUR/none/s{sp['split']}", te, pred)
    C.save_json(rows, "stage2_reference_baselines.json")


def stage3(df, selected: tuple[str, str]):
    jobs = []
    for sp, seed, tr, te in time_splits(df):
        window = df[df["period"].isin(sp["train_periods"])]
        tr_h, te_h = C.add_history(window, tr, te)
        extra = {"split": sp["split"], "test_period": sp["test_period"], "split_kind": "time"}
        feats_h = C.PRE_FEATURES + C.HIST_FEATURES
        m, s = selected
        cfgs = [(m, s, feats_h, "pre-departure + history"), ("HGB", None, C.PRE_FEATURES, "pre-departure"),
                ("HGB", None, feats_h, "pre-departure + history"), ("RF", "ROS", feats_h, "pre-departure + history")]
        seen = set()
        for mm, ss, ff, fname in cfgs:
            key = f"{mm}/{ss or 'none'}/{'H' if ff is feats_h else 'P'}/s{sp['split']}"
            if key in seen:
                continue
            seen.add(key)
            jobs.append(("stage3", key, mm, ss, ff, tr_h, te_h, seed, "time", {**extra, "features": fname}))
    run_jobs("stage3", jobs)


def stage4(df):
    jobs = []
    for lname, feats in C.LADDER.items():
        if not lname.startswith(("L0", "L1")):
            for r, seed, tr, te in random_splits(df):
                jobs.append(("stage4", f"{lname[:2]}/RF/ROS/random/r{r}", "RF", "ROS", feats, tr, te, seed, "strat",
                             {"features": lname, "split": r, "split_kind": "random"}))
        if not lname.startswith("L4"):
            for sp, seed, tr, te in time_splits(df):
                jobs.append(("stage4", f"{lname[:2]}/RF/ROS/time/s{sp['split']}", "RF", "ROS", feats, tr, te, seed, "time",
                             {"features": lname, "split": sp["split"], "split_kind": "time", "test_period": sp["test_period"]}))
    run_jobs("stage4", jobs)


if __name__ == "__main__":
    data = C.load_sample()
    data["row"] = np.arange(len(data))
    which = sys.argv[1]
    if which == "stage1":
        stage1(data)
    elif which == "stage2":
        stage2(data)
    elif which == "stage2ref":
        reference_baselines(data)
    elif which == "stage3":
        sel = json.loads((C.REPORTS / "stage2_selected.json").read_text())
        stage3(data, (sel["model"], None if sel["sampler"] == "none" else sel["sampler"]))
    elif which == "stage4":
        stage4(data)
