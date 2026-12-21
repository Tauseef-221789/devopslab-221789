"""Write the LaTeX bodies of the results tables from the result files in reports/ (no number typed by hand).

Run from the repository root:  python paper/make_tables.py
Writes paper/tables/*.tex, included by the manuscript with \\input.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"
OUT = ROOT / "paper" / "tables"
OUT.mkdir(parents=True, exist_ok=True)
MODEL = {"DT": "DT", "RF": "RF", "SVC": "SVC", "LR": "LR", "KNN": "KNN", "NB": "NB", "HGB": "HGB"}
ORDER = ["DT", "RF", "SVC", "LR", "KNN", "NB"]
SAMP = {"ROS": "ROS", "SMOTE": "SMOTE", "ADASYN": "ADASYN", "none": "none"}


def load(name):
    return json.loads((REP / name).read_text())


def ms(rec, m, nd=3):
    return f"{rec[m + '_mean']:.{nd}f}\\,$\\pm$\\,{rec[m + '_sd']:.{nd}f}"


def f(x, nd=3):
    return f"{x:.{nd}f}"


def table_reproduction():
    rows = load("stage1_reproduction.json")["rows"]
    idx = {(r["features"][:2], r["model"], r["sampler"]): r for r in rows}
    lines = []
    for m in ORDER:
        for s in ["ROS", "SMOTE", "ADASYN"]:
            b = idx[("L0", m, s)]["baseline_reported"]
            l0, l1 = idx[("L0", m, s)], idx[("L1", m, s)]
            lines.append(" & ".join([
                MODEL[m] if s == "ROS" else "", s,
                f(b["accuracy"], 2), f(b["f1"], 2), f(b["mcc"], 2), f(b["roc_auc"], 2),
                f(l0["accuracy_mean"]), f(l0["f1_weighted_mean"]), f(l0["mcc_mean"]),
                f(l1["accuracy_mean"]), f(l1["f1_weighted_mean"]), f(l1["f1_macro_mean"]), f(l1["mcc_mean"]), f(l1["roc_auc_mean"]),
            ]) + r" \\")
        if m != ORDER[-1]:
            lines.append(r"\addlinespace[1pt]")
    (OUT / "tab_reproduction.tex").write_text("\n".join(lines) + "\n")
    # largest SD across all reproduction cells (stated in the caption footnote)
    sds = [r[k] for r in rows for k in r if k.endswith("_sd") and k.split("_sd")[0] in ("accuracy", "f1_weighted", "f1_macro", "mcc", "roc_auc")]
    (OUT / "tab_reproduction_maxsd.tex").write_text(f"{max(sds):.3f}")


if __name__ == "__main__":
    for fn in [table_reproduction]:
        try:
            fn()
            print("ok", fn.__name__)
        except FileNotFoundError as e:
            print("skip", fn.__name__, e.filename)
