"""Post hoc diagnostic (added after Stage 1 results were seen): does KNN fail because integer-coded identifiers
dominate its distance? KNN + ROS on L1 inputs, with and without flight number, flight date, origin and destination
codes, over the five Stage 1 random splits. Writes reports/knn_diagnostic.json."""
import os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import common as C
import run_stages as R

df = C.load_sample(); df["row"] = np.arange(len(df))
L1 = C.LADDER["L1 minus arrival delay"]
ids = ["Flight_Number_Reporting_Airline", "FlightDateOrd", "Origin", "Dest"]
res = {"with identifier codes": [], "without identifier codes": []}
for r, seed, tr, te in R.random_splits(df):
    for name, feats in [("with identifier codes", L1), ("without identifier codes", [f for f in L1 if f not in ids])]:
        enc = C.Encoder(feats).fit(tr)
        pipe, _ = C.make_pipeline("KNN", "ROS", seed)
        pipe.set_params(clf__n_neighbors=15)
        pipe.fit(enc.transform(tr), tr["DelayClass"].to_numpy())
        m, _ = C.evaluate(pipe, enc.transform(te), te["DelayClass"].to_numpy())
        res[name].append(m)
out = {k: {m: [float(np.mean([x[m] for x in v])), float(np.std([x[m] for x in v], ddof=1))] for m in ["accuracy", "f1_macro", "mcc"]} for k, v in res.items()}
out["note"] = "post hoc; k fixed at 15; mean and SD over the 5 Stage 1 random splits; removed: " + ", ".join(ids)
C.save_json(out, "knn_diagnostic.json"); print(out)

# Second post hoc check: same KNN + ROS on all L1 inputs, MinMax scaling replaced by a quantile (rank) transform.
from sklearn.preprocessing import QuantileTransformer
from imblearn.pipeline import Pipeline
from imblearn.over_sampling import RandomOverSampler
from sklearn.neighbors import KNeighborsClassifier
rq = []
for r, seed, tr, te in R.random_splits(df):
    enc = C.Encoder(L1).fit(tr)
    pipe = Pipeline([("scale", QuantileTransformer(n_quantiles=1000, random_state=seed)), ("sample", RandomOverSampler(random_state=seed)),
                     ("clf", KNeighborsClassifier(n_neighbors=15, n_jobs=1))])
    pipe.fit(enc.transform(tr), tr["DelayClass"].to_numpy())
    m, _ = C.evaluate(pipe, enc.transform(te), te["DelayClass"].to_numpy())
    rq.append(m)
out["quantile scaling, all L1 inputs"] = {m: [float(np.mean([x[m] for x in rq])), float(np.std([x[m] for x in rq], ddof=1))] for m in ["accuracy", "f1_macro", "mcc"]}
d = df["DepDelay"]
out["dep_delay_minmax_note"] = {"min": float(d.min()), "max": float(d.max()), "p95": float(d.quantile(0.95)),
                                 "p95_scaled": float((d.quantile(0.95) - d.min()) / (d.max() - d.min()))}
C.save_json(out, "knn_diagnostic.json"); print(out)
