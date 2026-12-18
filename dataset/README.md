# Research dataset

`flight_delay_results.csv` is the benchmark-results table behind the research paper
(*Flight delay prediction benchmark*, see `paper/`). It is the single source of truth:
the PHP API reads it, the Docker image bakes it in, and the CI pipelines validate it.

| Property | Value |
| --- | --- |
| Rows | 36 experiments (18 `paper_style`, 18 `pre_departure`) |
| Models | Random Forest, Gradient Boosting, SVC, Logistic Regression, Naive Bayes, KNN |
| Samplers | RandomOverSampler, SMOTE, ADASYN |
| Training rows per run | 30 000 |

## Columns

| Column | Meaning |
| --- | --- |
| `Setting` | `paper_style` (published feature set) or `pre_departure` (only features known before take-off) |
| `Model`, `Sampler` | Classifier and class-imbalance sampler used |
| `train_rows` | Rows used for training |
| `cv_*` | 5-fold cross-validation accuracy, its std-dev, macro F1, MCC and ROC-AUC |
| `test_*` | Held-out test accuracy, macro precision/recall/F1, weighted F1, MCC and ROC-AUC |
| `seconds` | Wall-clock training time |

No personal data and no raw flight records are included, so the file is safe to publish.
