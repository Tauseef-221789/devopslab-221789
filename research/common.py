"""Shared definitions for the four experimental stages (see reports/decisions.md)."""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from imblearn.over_sampling import ADASYN, SMOTE, RandomOverSampler
from imblearn.pipeline import Pipeline
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, matthews_corrcoef, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import MinMaxScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "processed" / "sample.parquet"
REPORTS = ROOT / "reports"
PRED_DIR = REPORTS / "predictions"
SEED = 2026
TRAIN_ROWS = 30_000
TUNE_ROWS = 10_000
SVC_ROWS = int(__import__("os").environ.get("SVC_ROWS", "10000"))  # D22, D25
CLASSES = np.array([0, 1, 2])
CLASS_NAMES = ["small (<15 min)", "medium (15-44 min)", "large (>=45 min)"]
CATEGORICAL = ["Reporting_Airline", "Origin", "Dest"]

# Inputs listed by the baseline (p. 7), minus DelayCategory (the label itself). Names mapped to BTS fields.
PAPER_FEATURES = [
    "FlightDateOrd", "DayOfWeek", "Month", "Reporting_Airline", "Flight_Number_Reporting_Airline",
    "Origin", "Dest", "CRSDepTime", "CRSArrTime", "Distance", "DepTime", "ArrTime", "DepDelay",
    "ArrDelay", "TaxiOut", "TaxiIn", "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay",
    "LateAircraftDelay", "PrevFlightDelay", "DayOfYear", "DepHourBin",
]
CAUSES = ["CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay"]
IN_FLIGHT = ["DepTime", "ArrTime", "DepDelay", "TaxiOut", "TaxiIn"]
LADDER = {
    "L0 baseline inputs as listed": PAPER_FEATURES,
    "L1 minus arrival delay": [f for f in PAPER_FEATURES if f != "ArrDelay"],
    "L2 minus delay-cause minutes": [f for f in PAPER_FEATURES if f != "ArrDelay" and f not in CAUSES],
    "L3 minus in-flight observations": [f for f in PAPER_FEATURES if f != "ArrDelay" and f not in CAUSES + IN_FLIGHT],
}
PRE_FEATURES = [
    "Month", "DayOfWeek", "DayOfYear", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin",
    "Dest", "CRSDepTime", "CRSArrTime", "DepHourBin", "CRSElapsedTime", "Distance",
]
LADDER["L4 pre-departure schedule only"] = PRE_FEATURES

READABLE = {
    "FlightDateOrd": "Flight date", "DayOfWeek": "Day of week", "Month": "Month", "DayOfYear": "Day of year",
    "Reporting_Airline": "Carrier", "Flight_Number_Reporting_Airline": "Flight number", "Origin": "Origin airport",
    "Dest": "Destination airport", "CRSDepTime": "Scheduled departure time", "CRSArrTime": "Scheduled arrival time",
    "DepHourBin": "Departure-hour bin", "CRSElapsedTime": "Scheduled block time", "Distance": "Distance",
    "PrevFlightDelay": "Previous-leg arrival delay", "DepDelay": "Departure delay", "ArrDelay": "Arrival delay",
}

SAMPLERS = {
    "ROS": lambda s: RandomOverSampler(random_state=s),
    "SMOTE": lambda s: SMOTE(random_state=s, k_neighbors=5),
    "ADASYN": lambda s: ADASYN(random_state=s, n_neighbors=5),
}

MODELS = {
    "DT": (lambda s: DecisionTreeClassifier(random_state=s), {"clf__max_depth": [8, 16, None]}),
    "RF": (lambda s: RandomForestClassifier(n_estimators=200, n_jobs=int(__import__("os").environ.get("MODEL_THREADS", "1")), random_state=s),
           {"clf__max_depth": [16, None]}),
    "SVC": (lambda s: SVC(kernel="rbf", gamma="scale", random_state=s, cache_size=1000), {"clf__C": [1.0, 10.0]}),
    "LR": (lambda s: LogisticRegression(max_iter=2000), {"clf__C": [0.1, 1.0, 10.0]}),
    "KNN": (lambda s: KNeighborsClassifier(n_jobs=1), {"clf__n_neighbors": [5, 15, 31]}),
    "NB": (lambda s: GaussianNB(), {"clf__var_smoothing": [1e-9, 1e-6, 1e-3]}),
    "HGB": (lambda s: HistGradientBoostingClassifier(class_weight="balanced", max_iter=300, random_state=s),
            {"clf__learning_rate": [0.05, 0.1]}),
}
MODEL_NAMES = {"DT": "Decision Tree", "RF": "Random Forest", "SVC": "SVC", "LR": "Logistic Regression",
               "KNN": "KNN", "NB": "Naive Bayes", "HGB": "Hist. gradient boosting"}


def load_sample() -> pd.DataFrame:
    df = pd.read_parquet(SAMPLE)
    df["FlightDateOrd"] = (df["FlightDate"] - pd.Timestamp("2018-01-01")).dt.days.astype("int32")
    df["day"] = df["FlightDate"].dt.strftime("%Y-%m-%d")
    for c in ["DepTime", "ArrTime", "DepDelay", "TaxiOut", "TaxiIn", "CRSElapsedTime"]:
        df[c] = df[c].fillna(df[c].median())
    return df


class Encoder:
    """Ordinal codes for carrier and airports learned on training rows; unseen codes map to -1 (D11)."""

    def __init__(self, features: list[str]):
        self.features = features
        self.maps: dict[str, dict] = {}

    def fit(self, df: pd.DataFrame) -> "Encoder":
        for c in CATEGORICAL:
            if c in self.features:
                self.maps[c] = {v: i for i, v in enumerate(sorted(df[c].dropna().unique()))}
        return self

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        cols = []
        for c in self.features:
            if c in self.maps:
                cols.append(df[c].map(self.maps[c]).fillna(-1).to_numpy(dtype=float))
            else:
                cols.append(df[c].to_numpy(dtype=float))
        return np.column_stack(cols)


def make_pipeline(model: str, sampler: str | None, seed: int) -> tuple[Pipeline, dict]:
    build, grid = MODELS[model]
    steps = [("scale", MinMaxScaler())]
    if sampler:
        steps.append(("sample", SAMPLERS[sampler](seed)))
    steps.append(("clf", build(seed)))
    return Pipeline(steps), grid


def scores_matrix(pipe, X: np.ndarray) -> np.ndarray:
    clf = pipe
    if hasattr(clf, "predict_proba") and not isinstance(pipe.steps[-1][1], SVC):
        return clf.predict_proba(X)
    return clf.decision_function(X)


def metrics(y: np.ndarray, pred: np.ndarray, score: np.ndarray | None = None) -> dict:
    out = {
        "accuracy": accuracy_score(y, pred),
        "f1_macro": f1_score(y, pred, average="macro", labels=CLASSES, zero_division=0),
        "f1_weighted": f1_score(y, pred, average="weighted", labels=CLASSES, zero_division=0),
        "mcc": matthews_corrcoef(y, pred),
    }
    per_class = f1_score(y, pred, average=None, labels=CLASSES, zero_division=0)
    recall = [float(((pred == c) & (y == c)).sum() / max((y == c).sum(), 1)) for c in CLASSES]
    out.update({f"f1_class{c}": float(per_class[c]) for c in CLASSES})
    out.update({f"recall_class{c}": recall[c] for c in CLASSES})
    if score is not None:
        aucs = [roc_auc_score(y == c, score[:, c]) for c in CLASSES if 0 < (y == c).sum() < len(y)]
        out["roc_auc"] = float(np.mean(aucs))
    return {k: float(v) for k, v in out.items()}


def fit_tuned(model: str, sampler: str | None, X: np.ndarray, y: np.ndarray, seed: int, cv) -> tuple[Pipeline, dict, float, np.ndarray]:
    """Grid search on a TUNE_ROWS subsample of the training part (D12), then refit on the whole training part."""
    pipe, grid = make_pipeline(model, sampler, seed)
    rng = np.random.default_rng(seed)
    t0 = time.time()
    fit_idx = np.arange(len(y))
    if model == "SVC" and len(y) > SVC_ROWS:  # D22
        keep = np.sort(rng.choice(len(y), size=SVC_ROWS, replace=False))
        X, y = X[keep], y[keep]
        fit_idx = keep
        if callable(cv):
            base_cv = cv
            cv = lambda sub, base_cv=base_cv, keep=keep: base_cv(keep[sub])
    if len(grid) and any(len(v) > 1 for v in grid.values()):
        sub = np.sort(rng.choice(len(y), size=min(TUNE_ROWS, len(y)), replace=False))
        folds = cv(sub) if callable(cv) else StratifiedKFold(3, shuffle=True, random_state=seed)
        gs = GridSearchCV(pipe, grid, scoring="f1_macro", cv=folds, n_jobs=1,
                          error_score="raise")
        gs.fit(X[sub], y[sub])
        best = gs.best_params_
    else:
        best = {}
    pipe.set_params(**best)
    pipe.fit(X, y)
    return pipe, {k.replace("clf__", ""): v for k, v in best.items()}, time.time() - t0, fit_idx


def evaluate(pipe, X: np.ndarray, y: np.ndarray) -> tuple[dict, np.ndarray]:
    pred = pipe.predict(X)
    return metrics(y, pred, scores_matrix(pipe, X)), pred


# ----- time-ordered rolling-origin splits (D8) -----
def periods(df: pd.DataFrame) -> list[str]:
    return sorted(df["period"].unique())


def rolling_splits(df: pd.DataFrame, n_test: int = 6, window: int = 8) -> list[dict]:
    ps = periods(df)
    out = []
    for i, test_p in enumerate(ps[-n_test:]):
        k = ps.index(test_p)
        out.append({"split": i, "test_period": test_p, "train_periods": ps[k - window:k]})
    return out


def draw_train(df: pd.DataFrame, train_periods: list[str], n: int, seed: int) -> pd.DataFrame:
    pool = df[df["period"].isin(train_periods)]
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(pool), size=min(n, len(pool)), replace=False))
    return pool.iloc[idx]


def time_cv(train: pd.DataFrame):
    """Inner time-ordered folds for tuning: validate on each of the last three training months, train on earlier months."""
    per = train["period"].to_numpy()
    ps = sorted(set(per))

    def folds(sub: np.ndarray):
        sp = per[sub]
        res = []
        for v in ps[-3:]:
            tr = np.where(sp < v)[0]
            va = np.where(sp == v)[0]
            if len(tr) and len(va):
                res.append((tr, va))
        return res
    return folds


# ----- historical delay-rate features (D15) -----
HIST_KEYS = {
    "Origin": ["Origin"], "Dest": ["Dest"], "Carrier": ["Reporting_Airline"], "Route": ["Origin", "Dest"],
    "OriginHour": ["Origin", "DepHourBin"], "Flight": ["Reporting_Airline", "Flight_Number_Reporting_Airline"],
}
HIST_FEATURES = [f"hr_{k}_{c}" for k in HIST_KEYS for c in (1, 2)]


def _rates(src: pd.DataFrame, dst: pd.DataFrame, prior: np.ndarray, m: float = 50.0) -> pd.DataFrame:
    """Smoothed share of medium (1) and large (2) delays per key: (count_c + m * prior_c) / (n + m)."""
    out = pd.DataFrame(index=dst.index)
    for name, keys in HIST_KEYS.items():
        counts = pd.crosstab([src[k] for k in keys], src["DelayClass"]).reindex(columns=[0, 1, 2], fill_value=0)
        n = counts.sum(axis=1)
        rates = pd.DataFrame({c: (counts[c] + m * prior[c]) / (n + m) for c in (1, 2)})
        rates.index.names = keys
        j = dst[keys].merge(rates.reset_index(), on=keys, how="left")
        for c in (1, 2):
            v = j[c].to_numpy(dtype=float)
            out[f"hr_{name}_{c}"] = np.where(np.isnan(v), prior[c], v)
    return out


def add_history(window: pd.DataFrame, train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rates from the training window only. Training rows get out-of-fold rates (by month) so a row never
    sees its own label; test rows get rates from the whole window."""
    prior = np.bincount(window["DelayClass"], minlength=3) / len(window)
    tr = train.copy()
    tr[HIST_FEATURES] = np.nan
    for p in sorted(train["period"].unique()):
        mask = tr["period"] == p
        tr.loc[mask, HIST_FEATURES] = _rates(window[window["period"] != p], tr[mask], prior).to_numpy()
    te = test.copy()
    te[HIST_FEATURES] = _rates(window, te, prior).to_numpy()
    return tr, te


# ----- day-block bootstrap (D17) -----
def day_bootstrap_diff(days: np.ndarray, y: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray,
                       n_boot: int = 2000, seed: int = SEED) -> dict:
    """Percentile CI of the macro-F1 difference (a - b), resampling whole days."""
    uniq, inv = np.unique(days, return_inverse=True)
    groups = [np.where(inv == g)[0] for g in range(len(uniq))]
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        idx = np.concatenate([groups[g] for g in pick])
        diffs[b] = (f1_score(y[idx], pred_a[idx], average="macro", labels=CLASSES, zero_division=0)
                    - f1_score(y[idx], pred_b[idx], average="macro", labels=CLASSES, zero_division=0))
    point = (f1_score(y, pred_a, average="macro", labels=CLASSES, zero_division=0)
             - f1_score(y, pred_b, average="macro", labels=CLASSES, zero_division=0))
    return {"diff": float(point), "ci_low": float(np.percentile(diffs, 2.5)), "ci_high": float(np.percentile(diffs, 97.5)),
            "n_days": int(len(uniq)), "n_boot": n_boot}


def save_json(obj, name: str) -> None:
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / name).write_text(json.dumps(obj, indent=2, default=float))


def summarise(rows: list[dict], keys: list[str], metric_names=("accuracy", "f1_macro", "f1_weighted", "mcc", "roc_auc")) -> list[dict]:
    df = pd.DataFrame(rows)
    out = []
    for k, g in df.groupby(keys, sort=False):
        k = k if isinstance(k, tuple) else (k,)
        rec = dict(zip(keys, k))
        rec["n_splits"] = int(len(g))
        for m in metric_names:
            if m in g:
                rec[f"{m}_mean"] = float(g[m].mean())
                rec[f"{m}_sd"] = float(g[m].std(ddof=1)) if len(g) > 1 else 0.0
        out.append(rec)
    return out
