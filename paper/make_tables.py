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


def runs(stage):
    return [json.loads(x) for x in (REP / f"{stage}_runs.jsonl").read_text().splitlines() if x.strip()]


def pm(m, sd, nd=3):
    return f"{m:.{nd}f}\\,$\\pm$\\,{sd:.{nd}f}"


def ci(b, nd=3):
    return f"{b['diff']:+.{nd}f} [{b['ci_low']:+.{nd}f}, {b['ci_high']:+.{nd}f}]"


def table_comparison():
    d = load("stage2_comparison.json")
    rows = {(r["model"], r["sampler"]): r for r in d["rows"]}
    sel = d["selected"]
    paired = {p["b"].split(":")[1].split("/")[0]: p for p in d["paired_vs_selected"]}
    lines = []
    for m in ORDER:
        best = max((r for r in d["rows"] if r["model"] == m), key=lambda r: r["f1_macro_mean"])
        cells = [MODEL[m]]
        for s in ["none", "ROS", "SMOTE", "ADASYN"]:
            r = rows[(m, s)]
            txt = pm(r["f1_macro_mean"], r["f1_macro_sd"])
            cells.append(f"\\textbf{{{txt}}}" if s == best["sampler"] else txt)
        cells += [f(best["accuracy_mean"]), f(best["mcc_mean"]), f(best["roc_auc_mean"]), f(best["train_f1_macro_mean"])]
        if m == sel["model"]:
            cells.append("selected")
        else:
            p = paired[m]
            cells.append(f"{p['mean_diff']:+.3f} ({p['wins']}/{p['n_splits']})".replace("-0.", "$-$0."))
        lines.append(" & ".join(cells) + r" \\")
    lines.append(r"\midrule")
    refmap = {"MAJ": "Majority class", "HOUR": "Departure-hour rule"}
    for r in d["reference"]:
        key = [k for k, v in refmap.items() if v == r["model"]][0]
        p = paired[key]
        cells = [r["model"].replace("Majority class", "Majority rule"), pm(r["f1_macro_mean"], r["f1_macro_sd"]), "--", "--", "--",
                 f(r["accuracy_mean"]), f(r["mcc_mean"]), f(r["roc_auc_mean"]), "--", f"{p['mean_diff']:+.3f} ({p['wins']}/{p['n_splits']})"]
        lines.append(" & ".join(cells) + r" \\")
    (OUT / "tab_comparison.tex").write_text("\n".join(lines) + "\n")


def table_improvement():
    d = load("stage3_improvement.json")
    names = {"HGB": "Gradient boosting", "RF": "Random forest", "DT": "Decision tree", "SVC": "SVC", "LR": "Logistic regression", "KNN": "KNN", "NB": "Naive Bayes"}
    rows = {r["config"]: r for r in d["rows"]}
    lines = []
    for t in sorted(d["tests"], key=lambda t: -t["mean_diff"]):
        r = rows[t["config"]]
        m, s, tag = t["config"].split("/")
        feat = "schedule + rates" if tag == "H" else "schedule"
        samp = "class weights" if s == "none" else s
        verdict = "better" if t["better_by_rule"] else "not better"
        lines.append(" & ".join([f"{names[m]} ({samp})", feat, pm(r["f1_macro_mean"], r["f1_macro_sd"]),
                                 f"{t['mean_diff']:+.3f}", f"{t['sd_diff']:.3f}", f"{t['wins']}/{t['n_splits']}",
                                 ci(t["pooled_bootstrap"]), "yes" if t["criterion_a_mean_gain_exceeds_sd"] else "no",
                                 ("yes (neg.)" if t["pooled_bootstrap"]["ci_high"] < 0 else "yes") if t["criterion_b_ci_excludes_zero"] else "no", verdict]) + r" \\")
    (OUT / "tab_improvement.tex").write_text(("\n".join(lines) + "\n").replace("-0.", "$-$0."))
    sel = d["stage2_selected"]
    (OUT / "tab_improvement_ref.tex").write_text(
        f"{names[sel['model']]} ({'no resampling' if sel['sampler'] == 'none' else sel['sampler']}), macro-F1 {pm(sel['f1_macro_mean'], sel['f1_macro_sd'])}")


def table_importance():
    d = load("feature_importance.json")
    rank = d["ranking"]
    def val(x):
        v = f"{x:.4f}"
        return "0.0000" if v == "-0.0000" else v.replace("-", "$-$")

    rows = [f"{i + 1} & {g['group'].replace('block time', 'elapsed time')} & {val(g['mean_drop'])}\\,$\\pm$\\,{g['sd_drop']:.4f} \\\\" for i, g in enumerate(rank)]
    (OUT / "tab_importance.tex").write_text("\n".join(rows[:10]) + "\n")


def table_ladder():
    d = load("stage4_ladder.json")["rows"]
    idx = {(r["features"][:2], r["split_kind"]): r for r in d}
    names = {"L0": "L0 as listed", "L1": "L1 $-$arr.\\ delay", "L2": "L2 $-$causes",
             "L3": "L3 $-$in-flight", "L4": "L4 schedule"}
    lines = []
    for k in ["L0", "L1", "L2", "L3", "L4"]:
        a, b = idx[(k, "random")], idx[(k, "time")]
        lines.append(" & ".join([names[k], f(a["accuracy_mean"]), pm(a["f1_macro_mean"], a["f1_macro_sd"]), f(a["mcc_mean"]),
                                 f(b["accuracy_mean"]), pm(b["f1_macro_mean"], b["f1_macro_sd"]), f(b["mcc_mean"])]) + r" \\")
    (OUT / "tab_ladder.tex").write_text("\n".join(lines) + "\n")


def table_hyper():
    from collections import Counter
    r = runs("stage2")
    grids = {"DT": ("max\\_depth", "8, 16, none"), "RF": ("max\\_depth", "16, none"), "SVC": ("$C$", "1, 10"),
             "LR": ("$C$", "0.1, 1, 10"), "KNN": ("$k$", "5, 15, 31"), "NB": ("var\\_smoothing", "$10^{-9}$, $10^{-6}$, $10^{-3}$")}
    lines = []
    for m in ORDER:
        vals = Counter(str(list(x["params"].values())[0]) for x in r if x["model"] == m)
        v, n = vals.most_common(1)[0]
        tot = sum(vals.values())
        v = {"None": "none", "10.0": "10", "1.0": "1", "1e-09": "$10^{-9}$", "1e-06": "$10^{-6}$", "0.001": "$10^{-3}$"}.get(v, v)
        lines.append(f"{MODEL[m]} & {grids[m][0]} & {grids[m][1]} & {v} ({n}/{tot}) \\\\")
    if (REP / "stage3_runs.jsonl").exists():
        vals = Counter(str(x["params"].get("learning_rate")) for x in runs("stage3") if x["model"] == "HGB")
        v, n = vals.most_common(1)[0]
        lines.append(f"HGB & learning rate & 0.05, 0.1 & {v} ({n}/{sum(vals.values())})\\textsuperscript{{a}} \\\\")
    (OUT / "tab_hyper.tex").write_text("\n".join(lines) + "\n")


def table_runtime():
    lines = []
    for st, name in [("stage1", "1: reproduction"), ("stage2", "2: model comparison"), ("stage3", "3: improvement"), ("stage4", "4: leakage ladder")]:
        if not (REP / f"{st}_runs.jsonl").exists():
            continue
        r = runs(st)
        secs = [x["fit_seconds"] for x in r]
        lines.append(f"{name} & {len(r)} & {sum(secs) / 3600:.1f} & {max(secs) / 60:.1f} \\\\")
    (OUT / "tab_runtime.tex").write_text("\n".join(lines) + "\n")


def table_confusion():
    a = load("stage2_comparison.json")["subgroups_selected"]["confusion_rows_true_cols_pred"]
    b = load("stage3_improvement.json")["subgroups_primary"]["confusion_rows_true_cols_pred"]
    lines = [" & ".join([c] + [f"{v:,}" for v in a[i] + b[i]]) + r" \\" for i, c in enumerate(["small", "medium", "large"])]
    (OUT / "tab_confusion.tex").write_text("\n".join(lines) + "\n")


def table_best():
    """Best and second-best configurations of each stage (macro-F1), plus the two reference rules."""
    def row(name, r, cells=None):
        return f"{name} & {f(r['accuracy_mean'])} & {pm(r['f1_macro_mean'], r['f1_macro_sd'])} & {f(r['mcc_mean'])} & {f(r['roc_auc_mean'])} \\\\"

    def head(txt):
        return f"\\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{txt}}}}} \\\\"

    s1 = load("stage1_reproduction.json")["rows"]
    s2 = load("stage2_comparison.json")
    s3 = load("stage3_improvement.json")
    top = lambda rows: sorted(rows, key=lambda r: -r["f1_macro_mean"])[:2]
    name3 = {"HGB/none/H": "HGB, rates", "RF/SMOTE/H": "RF + SMOTE, rates", "HGB/none/P": "HGB", "RF/ROS/H": "RF + ROS, rates"}
    lines = [head("Stage 1, random split, L0 (18 configurations)")]
    l0 = [r for r in s1 if r["features"].startswith("L0")]
    assert sum(r["f1_macro_mean"] == 1.0 for r in l0) == 6, "DT and RF tie at 1.000 with every sampler"
    lines.append(row("DT and RF, all samplers (tie)", top(l0)[0]))
    lines.append(head("Stage 1, random split, L1 (18 configurations)"))
    lines += [row(f"{r['model']} + {r['sampler']}", r) for r in top([r for r in s1 if r["features"].startswith("L1")])]
    lines.append(head("Stage 2, time-ordered split, L4 (24 configurations)"))
    lines += [row(f"{r['model']} + {r['sampler']}", r) for r in top(s2["rows"])]
    lines.append(head("Stage 3, time-ordered split, L4 plus additions (4 configurations)"))
    lines += [row(name3[r["config"]], r) for r in top(s3["rows"])]
    lines.append(head("Reference rules, time-ordered split"))
    lines += [row(r["model"].replace("Majority class", "Majority rule"), r) for r in s2["reference"]]
    (OUT / "tab_best.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    for fn in [table_best, table_confusion, table_reproduction, table_comparison, table_improvement, table_importance, table_ladder, table_hyper, table_runtime]:
        try:
            fn()
            print("ok", fn.__name__)
        except (FileNotFoundError, KeyError, IndexError) as e:
            print("skip", fn.__name__, getattr(e, "filename", e))
