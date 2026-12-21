# Research dataset

`flight_delay_results.csv` is the results table that the PHP API serves and the dashboard shows. It is generated
from this study's result files by `python research/export_dashboard_csv.py` (see `paper/` and `reports/`); no
number in it is typed by hand. An earlier version of this file, of unknown origin, was replaced on 2026-12-22
(decision D1 in `reports/decisions.md`).

The raw data are the public US Bureau of Transportation Statistics on-time records (January, April, July and
October of 2018-2022), downloaded by `scripts/download_bts.sh` and reduced to a 400,000-flight working sample by
`research/prepare_data.py`. They are not committed because of their size (about 540 MB).

| Property | Value |
| --- | --- |
| Rows | 36 configurations (18 `paper_style`, 18 `pre_departure`) |
| Models | Random Forest, Decision Tree, SVC, Logistic Regression, KNN, Naive Bayes |
| Samplers | RandomOverSampler, SMOTE, ADASYN |
| Target | arrival delay class: small (< 15 min), medium (15-44 min), large (>= 45 min) |

## Settings

| Setting | Meaning |
| --- | --- |
| `paper_style` | Stage 1 of the study: the baseline paper's inputs as listed (including the arrival delay and the delay-cause minutes), random stratified 80/20 split of 37,500 flights, 5 seeds |
| `pre_departure` | Stage 2 of the study: only schedule fields known before departure, rolling-origin time-ordered split, 6 test months (2021-07 to 2022-10) |

## Columns

| Column | Meaning |
| --- | --- |
| `Setting`, `Model`, `Sampler` | Configuration |
| `train_rows` | Flights the model was fitted on (SVC: 10,000 in Stage 1, 5,000 in Stage 2) |
| `cv_accuracy`, `cv_accuracy_std` | Mean and standard deviation of the held-out test accuracy over the repeated splits |
| `cv_f1_macro`, `cv_mcc`, `cv_roc_auc` | Mean over the repeated splits of macro-F1, MCC and one-vs-rest macro ROC-AUC |
| `test_accuracy`, `test_precision_macro`, `test_recall_macro`, `test_f1_macro`, `test_f1_weighted`, `test_mcc` | Computed once on all test flights of all splits pooled |
| `test_roc_auc` | Mean over the splits (class scores were not stored, so it cannot be pooled) |
| `seconds` | Mean fit time in seconds, including the inner grid search |

The `cv_` prefix is kept for compatibility with the API; in this version it means "mean over repeated splits", not
k-fold cross-validation. No personal data are included.
