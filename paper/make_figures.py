"""Draw every results chart of the manuscript from the result files in reports/.

Run from the repository root:  python paper/make_figures.py
No number is typed by hand: each chart reads reports/*.json or reports/*_runs.jsonl.
Charts are drawn at their printed width (IEEEtran: column 3.5 in, text 7.16 in) so they are not rescaled.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"
OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
COL, TEXT = 3.5, 7.16

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Nimbus Roman", "Liberation Serif", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "lines.linewidth": 1.1, "pdf.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
C1, C2, C3, GREY = "#1f4e79", "#c55a11", "#548235", "#7f7f7f"
MODEL_NAMES = {"DT": "Decision tree", "RF": "Random forest", "SVC": "SVC", "LR": "Logistic regression",
               "KNN": "KNN", "NB": "Naive Bayes", "HGB": "Gradient boosting"}
CLASS = ["small", "medium", "large"]


def load(name):
    return json.loads((REP / name).read_text())


def runs(stage):
    return pd.DataFrame([json.loads(x) for x in (REP / f"{stage}_runs.jsonl").read_text().splitlines() if x.strip()])


def fig_class_share():
    s = load("data_summary.json")
    per = s["per_month"]
    lab = [p["period"] for p in per]
    sh = np.array([p["class_share_full"] for p in per])
    fig, ax = plt.subplots(figsize=(COL, 1.9))
    x = np.arange(len(lab))
    ax.bar(x, sh[:, 1] * 100, color=C2, width=0.75, label="medium (15 to 44 min)")
    ax.bar(x, sh[:, 2] * 100, bottom=sh[:, 1] * 100, color=C1, width=0.75, label="large (45 min or more)")
    ax.set_xticks(x[::2], [lab[i] for i in range(0, len(lab), 2)], rotation=45, ha="right")
    ax.set_ylabel("Share of completed flights (%)")
    ax.axvspan(13.5, 19.5, color=GREY, alpha=0.12, lw=0)
    ax.text(16.5, ax.get_ylim()[1] * 0.97, "test months", ha="center", va="top", fontsize=7)
    ax.legend(frameon=False, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.18))
    fig.savefig(OUT / "fig_class_share.pdf")


def fig_learning_curve():
    lc = load("learning_curve.json")
    d = pd.DataFrame(lc["summary"])
    fig, ax = plt.subplots(figsize=(COL, 2.0))
    ax.errorbar(d["n_train"] / 1000, d["f1_macro_mean"], yerr=d["f1_macro_sd"], color=C1, marker="o", ms=3.5, capsize=2)
    ax.set_xscale("log")
    ticks = d["n_train"].to_numpy() / 1000
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.axvline(30, color=GREY, ls="--", lw=0.8)
    ax.text(31, ax.get_ylim()[0], " working size", fontsize=7, color=GREY, va="bottom")
    ax.set_xlabel("Training flights (thousands, log scale)")
    ax.set_ylabel("Macro-F1 (mean ± SD, 6 splits)")
    fig.savefig(OUT / "fig_learning_curve.pdf")


def fig_model_comparison():
    r = runs("stage2")
    ref = pd.DataFrame(load("stage2_reference_baselines.json"))
    best = r.groupby(["model", "sampler"])["f1_macro"].mean().reset_index().sort_values("f1_macro").groupby("model").tail(1)
    rows = []
    for _, b in best.iterrows():
        g = r[(r["model"] == b["model"]) & (r["sampler"] == b["sampler"])]
        rows.append((f"{MODEL_NAMES[b['model']]} ({b['sampler'] if b['sampler'] != 'none' else 'no resampling'})", g["f1_macro"].to_numpy()))
    r3 = runs("stage3") if (REP / "stage3_runs.jsonl").exists() else None
    if r3 is not None:
        for key, lab in [("HGB/none/H", "Gradient boosting + rates (Stage 3)")]:
            g = r3[r3["key"].str.startswith(key + "/")]
            if len(g):
                rows.append((lab, g["f1_macro"].to_numpy()))
    for m in ["Departure-hour rule", "Majority class"]:
        rows.append((m, ref[ref["model"] == m]["f1_macro"].to_numpy()))
    rows.sort(key=lambda x: x[1].mean())
    fig, ax = plt.subplots(figsize=(COL, 2.6))
    fig.subplots_adjust(left=0.45, right=0.98, top=0.98, bottom=0.16)
    for i, (lab, v) in enumerate(rows):
        col = C2 if "Stage 3" in lab else (GREY if lab in ("Majority class", "Departure-hour rule") else C1)
        ax.scatter(v, np.full(len(v), i) + np.linspace(-0.12, 0.12, len(v)), s=7, color=col, alpha=0.7, lw=0)
        ax.plot([v.mean()] * 2, [i - 0.3, i + 0.3], color=col, lw=1.6)
    ax.set_yticks(range(len(rows)), [x[0] for x in rows])
    ax.set_xlabel("Macro-F1 on each of the 6 test months (bar: mean)")
    ax.grid(axis="x", lw=0.3, alpha=0.5)
    fig.savefig(OUT / "fig_model_comparison.pdf", bbox_inches=None)


def fig_importance():
    fi = load("feature_importance.json")
    d = pd.DataFrame(fi["ranking"]).head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    fig.subplots_adjust(left=0.47, right=0.97, top=0.98, bottom=0.18)
    ax.barh(range(len(d)), d["mean_drop"], xerr=d["sd_drop"], color=C1, height=0.6, error_kw={"lw": 0.7, "capsize": 1.5})
    ax.set_yticks(range(len(d)), [g.replace("block time", "elapsed time") for g in d["group"]])
    ax.set_xlabel("Drop in macro-F1 when permuted\n(mean ± SD over 6 splits)")
    ax.axvline(0, color="black", lw=0.5)
    fig.savefig(OUT / "fig_importance.pdf", bbox_inches=None)


def fig_ladder():
    lad = pd.DataFrame(load("stage4_ladder.json")["rows"])
    rungs = sorted(lad["features"].unique())
    short = [r.split(" ", 1)[0] for r in rungs]
    fig, axes = plt.subplots(1, 2, figsize=(TEXT, 2.1), sharex=True)
    for ax, met, lab in [(axes[0], "accuracy", "Accuracy"), (axes[1], "f1_macro", "Macro-F1")]:
        for kind, col, mk, name in [("random", C2, "s", "random 80/20 split (5 seeds)"), ("time", C1, "o", "time-ordered split (6 splits)")]:
            g = lad[lad["split_kind"] == kind].set_index("features").reindex(rungs)
            ax.errorbar(range(len(rungs)), g[f"{met}_mean"], yerr=g[f"{met}_sd"], color=col, marker=mk, ms=3.5, capsize=2, label=name)
        ax.set_xticks(range(len(rungs)), ["L0\nas listed", "L1\n−arrival\ndelay", "L2\n−delay\ncauses", "L3\n−in-flight\nobs.", "L4\nschedule\nonly"][:len(rungs)])
        ax.set_ylabel(lab)
        ax.grid(axis="y", lw=0.3, alpha=0.5)
    rep = {r["model"] + "/" + r["sampler"]: r for r in load("stage1_reproduction.json")["rows"] if r["features"].startswith("L0")}
    b = rep["RF/ROS"]["baseline_reported"]
    axes[0].axhline(b["accuracy"], color=GREY, ls="--", lw=0.8)
    axes[0].text(len(rungs) - 1, b["accuracy"] + 0.005, "baseline study, reported", ha="right", va="bottom", fontsize=7, color=GREY)
    axes[0].legend(frameon=False, loc="lower left")
    fig.tight_layout(w_pad=2)
    fig.savefig(OUT / "fig_ladder.pdf")


def fig_confusion():
    s3 = load("stage3_improvement.json")
    cm = np.array(s3["subgroups_primary"]["confusion_rows_true_cols_pred"], dtype=float)
    norm = cm / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(COL * 0.62, 1.9))
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{norm[i, j]:.2f}", ha="center", va="center", fontsize=7.5, color="white" if norm[i, j] > 0.55 else "black")
    ax.set_xticks(range(3), CLASS)
    ax.set_yticks(range(3), CLASS)
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("True class")
    ax.spines[:].set_visible(False)
    fig.savefig(OUT / "fig_confusion.pdf")


if __name__ == "__main__":
    for f in [fig_class_share, fig_learning_curve, fig_model_comparison, fig_importance, fig_ladder, fig_confusion]:
        try:
            f()
            print("ok", f.__name__)
        except FileNotFoundError as e:
            print("skip", f.__name__, "(missing", Path(e.filename).name + ")")
