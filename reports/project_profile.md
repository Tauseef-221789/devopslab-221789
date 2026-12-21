# Project profile (written before any experiment, 2026-12-21)

## What this project is

- **Topic.** Multiclass classification of US domestic flight arrival delay (small < 15 min, medium 15-44 min, large >= 45 min), reproducing and stress-testing AlBassam and AlShahrani, "Flight delay prediction: Evaluating machine learning algorithms for enhanced accuracy", PLoS One 20(12): e0335141, 2025 (DOI 10.1371/journal.pone.0335141). Copy of the paper: `frontend/src/assets/paper.pdf`.
- **Task type.** Tabular multiclass classification under class imbalance; rows are flights, which are not independent (same day, same airport, same aircraft), and the data is ordered in time.
- **Baseline facts (page numbers of the PLoS One PDF).** Kaggle "Flight Status Prediction" dataset, 2018-2022, about 4,078,318 records and 61 columns (p. 6); three delay classes (Table 2, p. 8); 25 selected inputs that include ArrDelay, DepDelay, actual departure and arrival times, taxi times, the five delay-cause minutes and DelayCategory itself (p. 7); MinMax scaling, grid search, stratified 10-fold cross-validation and an 80/20 hold-out split (pp. 8-9); six classifiers (DT, RF, SVC, LR, KNN, NB) with Random Oversampling, SMOTE and ADASYN; best results RF + ROS and DT + SMOTE, accuracy 0.90, F1 0.91, MCC 0.74, ROC-AUC 0.87 (Tables 3-4, p. 10); KNN about 0.54 (Table 6).
- **Data used here.** The public source the Kaggle file is built from: US Bureau of Transportation Statistics (BTS) "Reporting Carrier On-Time Performance (1987-present)" monthly files, January, April, July and October of 2018-2022 (20 months), downloaded by `scripts/download_bts.sh`.
- **Stack.** Angular 17 frontend (nginx), PHP 8.3 REST API (Apache) serving `dataset/flight_delay_results.csv`, Playwright end-to-end tests, Docker Compose, three GitHub Actions workflows (backend-ci, frontend-ci, integration-e2e with gated publish and deploy), AWS EC2 (t3.micro, ap-southeast-2) pulling images from GHCR. No model-serving service, no Ansible, no training code in the repository before this study.
- **What existed before this study.** `dataset/flight_delay_results.csv` (36 rows: 6 models x 3 samplers x 2 settings, 30,000 training rows each) and `paper/research-paper.pdf` (a short report that states it used a "supplied CSV" and did not retrain anything). No script in the repository or its history produces that CSV. Its `seconds` column is between 10.1 and 12.9 s for every model, including SVC and Naive Bayes, which is not consistent with real training times; it therefore cannot be treated as a measured result and is not used as evidence in the paper (see decisions.md, D1).

## Adaptations of the handover prompt to this project

| Prompt said | Done instead | Why |
| --- | --- | --- |
| backend-php/, ml-service/ | backend/ (PHP) and no model service | That is the repository's real layout; no model service exists and none is built. |
| Python model in ml-service | Experiments in `research/` scripts run offline | The deployed system serves a results table, not a model. |
| Register, login, list, detail, prediction flows | Described as they exist (results list, filters, staged-prediction validation that returns 503) | The application has no accounts and no trained model in production. |
| Ansible playbook in the pipeline | Reported as absent, not built | Prompt: do not build absent modules; listed for the owner. |
| PR -> develop -> main | develop branch created from main (it did not exist) | The repository only had main and feature/*. |
| "Majority class" baseline | Used as is (task is classification) | - |
| Feature importance on named features | Done (tabular named features) | - |
| Dataset folder holds the data | Raw BTS files are downloaded by script (not committed, ~600 MB); a documented sample and the data dictionary are committed | Size. |

(Updated as the work proceeds.)
