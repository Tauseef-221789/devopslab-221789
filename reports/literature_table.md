# Literature comparison facts and reference-support map

Compiled 2026-12-21 for the paper's `paper/references.bib`. Every flight-delay cell below is filled only from the text of the source named in the last column ("full text" = journal full text read; "abstract only" = abstract read from Crossref or Semantic Scholar). Where the source did not state something, the cell says "not reported". "Not reported" means not reported in the text that was read, not that the paper omits it.

Notes for the main writer:
- The baseline's full text was not at the path given in the brief (`/tmp/claude-1000/s/906726964815/scratchpad/base.txt` did not exist). It was re-fetched as JATS XML from journals.plos.org and extracted to that path; everything about the baseline below is from that full text.
- Bibkeys marked `[reserve]` are verified but are not in `references.bib` (it is capped at 36 entries); their BibTeX is at the bottom of this file.
- "Observation" in the limitation column marks a statement that is our reading of what the source lists, not a claim made by the source.

## Table 1. Flight-delay studies

| bibkey | study and year | task (target) | dataset | method | evaluation and split | main reported result | limitation or difference for a leakage-aware, time-ordered, pre-departure study | source read |
|---|---|---|---|---|---|---|---|---|
| albassam2025flight | AlBassam and AlShahrani, 2025 (baseline) | 3-class classification of arrival delay: Small (<15 min), Medium (15-44 min), Large (>=45 min), binned from a "delay_hours" column | Kaggle "Flight Status Prediction"; about 4,078,318 records, 61 columns, 2018-2022 | DT, RF, SVC, LR, KNN, NB; Random Oversampling, SMOTE, ADASYN on training data; SelectKBest K=25; MinMaxScaler; grid search | `train_test_split` with test_size 0.2 (shuffling and stratification not stated in that section); stratified 10-fold CV and a hold-out test set (abstract); not time-ordered | Table 3: RF + Random Oversampling accuracy 0.90, F1 0.91, MCC 0.74, ROC-AUC 0.87; Table 4: DT + SMOTE accuracy 0.90, F1 0.91, MCC 0.74, ROC-AUC 0.87. Abstract gives F1 0.90, MCC 0.73 for the same two models | Source lists the 25 features, which include ArrDelay, DepDelay, ActualDepTime, ActualArrTime, TaxiOutTime, TaxiInTime, CarrierDelay, WeatherDelay, NASDelay, SecurityDelay, LateAircraft Delay and DelayCategory. Observation: several of these are only known after departure or arrival, or are the target itself, so the setting is not pre-departure. Observation: split is not time-ordered. Abstract and Table 3/4 disagree on F1 and MCC (0.90/0.73 vs 0.91/0.74) | full text |
| kalliguddi2017predictive | Kalliguddi and Leboulluec, 2017 | Delay identification in advance; target and classification vs regression not stated (uses decision trees, random forest and multiple linear regressions) | BTS data, year 2016, one million instances, 8 attributes | Decision trees, random forest, multiple linear regression | not reported | not reported (no metric in abstract) | Single-year BTS extract with 8 attributes; split and metrics not given in abstract | abstract only |
| meel2020predicting | Meel et al., 2020 | Predict whether the arrival of a flight will be delayed or not | not reported | LR, Decision Tree Regression, Bayesian Ridge, Random Forest Regression, Gradient Boosting Regression | not reported | not reported (no metric in abstract) | Regression models are used to predict a delayed/not-delayed outcome; dataset and split not given in abstract | abstract only |
| atlioglu2020supervised | Atlioglu et al., 2020 | Prediction of whether delays occur; exact target not stated | Real-world operations dataset from "a leading airline company"; period and size not reported | 11 ML models trained on datasets built by feature selection and transformation; CART, KNN, GBM, XGB, LGBM named | not reported | CART F-score 0.816, KNN F-score 0.807; GBM, XGB, LGBM F-scores around 0.810 | Single-airline proprietary data, not public BTS; split not stated in abstract | abstract only |
| qu2023flight | Qu et al., 2023 | Prediction of delay level of three-level flight chains (delay propagation); classification | Raw data from the China Air Traffic Management Bureau; 36,287 three-level flight chain records | CNN-based CondenseNet, CBAM-CondenseNet, CNN-MLSTM with SimAM | not reported | CBAM-CondenseNet accuracy 89.8% (8.7 percentage points above traditional ML on average); CNN-MLSTM accuracy 91.36% | Chinese network data, delay-propagation framing; split not stated in abstract | abstract only |
| guvercin2021forecasting | Guvercin et al., 2021 | Forecasting flight delays of an airport (airport-level time series; regression/forecasting) | Flight data over seven years, 305 US airports | Clustered Airport Modeling (CAM): a representative time series per airport group, common REG-ARIMA model with network features, Betweenness Centrality | not reported | "accurate forecasts" (no metric in abstract) | Time-series forecasting at airport level, not per-flight classification; no metric in abstract | abstract only |
| bisandu2022social | Bisandu et al., 2022 | Flight delay prediction; target and class definition not stated | dataset-1 and dataset-2; sources and sizes not reported | SSDCA-optimised deep recurrent neural network; Yeo-Johnson transformation; training uses the delayed flights as most relevant instances | not reported | Accuracy 0.9361 (dataset-1) and 0.9252 (dataset-2) | Training on delayed flights only is described; split and inputs not stated in abstract | abstract only |
| cai2022deep | Cai et al., 2022 | Flight delay prediction in a multi-airport network | not reported | Graph convolutional network with temporal convolutional block and adaptive graph block over time-evolving graph snapshots | not reported | Outperforms benchmark methods "with a satisfying accuracy improvement" (no number in abstract) | Network-level deep model; no metric or split in abstract | abstract only |
| kim2024prediction | Kim and Park, 2024 | Prediction of flight departure delays (classification, delay vs not; exact threshold not stated in abstract) | Over 10 years from ICN (Korea), JFK and MDW (US): 1,569,879, 773,347 and 404,507 instances | DT, RF, SVM, KNN, LR, XGBoost, LSTM; flight information captured at 2, 4, 8, 16, 24 and 48 h before departure | not reported | 2-h accuracy: ICN 0.749, JFK 0.852, MDW 0.785; 48-h accuracy: ICN 0.748, JFK 0.846, MDW 0.772 | Closest to a pre-departure framing (fixed lead times before departure); split method not stated in abstract | abstract only |
| yuan2025multi | Yuan et al., 2025 | Departure flight delay prediction (regression; outbound flights' delay as output) | not reported in abstract | Hybrid 3D-CNN, GCN and LSTM (3DF-DSCL) with multi-attribute inputs | not reported | MAE 0.26, a 14.47% reduction against 2D CNN+GCN+LSTM | Uses terminal-area trajectory and multi-area movement inputs; split not stated in abstract | abstract only |
| gui2020flight | Gui et al., 2020 | Several classification tasks and a regression task for flight delay | ADS-B messages combined with weather, flight schedule and airport information; size not reported | Random forest and LSTM compared | not reported | Random forest accuracy 90.2% for binary classification; LSTM overfitted on the limited dataset | Dataset assembled from ADS-B, not BTS; split not stated in abstract | abstract only |
| chen2019chained | Chen and Li, 2019 `[reserve]` | Delay prediction along an aircraft's itinerary (chained) | not reported | Multi-label random forest classification plus an approximated delay propagation model; optimal feature selection | not reported | No metric in abstract; departure delay and late arriving aircraft delay reported as the most important features | Uses departure delay as an input, i.e. post-departure information; no split or metric in abstract | abstract only |
| carvalho2021relevance | Carvalho et al., 2021 (review) | Not a prediction study: literature review of data science for flight delay research | not applicable | Taxonomy and systematic literature review | not applicable | Proposes a taxonomy of flight delay studies and describes field trends (no metric) | Use for background and taxonomy, not as a results comparator | abstract only (Semantic Scholar) |

Verified bibliographically but not tabulated, because no abstract could be retrieved (publisher pages returned HTTP 403, Crossref/Semantic Scholar/OpenAlex have no abstract): `li2023cnn` (Li et al., Expert Syst. Appl. 227, 120287, 2023, "A CNN-LSTM framework for flight delay prediction", `[reserve]`) and `rebollo2014characterization` (Rebollo and Balakrishnan, Transp. Res. Part C 44, 231-241, 2014, `[reserve]`). Semantic Scholar's machine-generated summary for Rebollo says it studies classifying delays above or below a threshold, predicting delay values, and the effect of threshold and forecast horizon; that is not the abstract and should not be quoted.

## Supporting abstract sentences (verbatim)

- **albassam2025flight** (abstract; full text for the split): "Model performance was rigorously assessed using stratified 10-fold cross-validation and further validated on a hold-out test set, employing multiple evaluation metrics: Accuracy, F1-score, Matthews Correlation Coefficient (MCC), and ROC-AUC." / "The results demonstrate that Random Forest combined with Random Oversampling and Decision Tree combined with SMOTE both achieved the highest predictive performance (accuracy 0.90, F1-score 0.90, MCC 0.73, ROC-AUC 0.87." Full text, Sec. 3.7: "The test_size parameter is set to 0.2, indicating that 20% of the data will be assigned for testing purposes". Full text, Sec. 3.2: "comprising approximately 4,078,318 records across 61 columns ... The dataset spans 2018-2022".
- **kalliguddi2017predictive**: "The data set extracted from Bureau of Transportation Statistics (BTS) [2] containing one million instances each having 8 attributes is used for the analysis." / "The data set is cleaned and imputed and techniques such as decision trees, random forest and multiple linear regressions are used."
- **meel2020predicting**: "In this paper, using machine learning models such as Logistic Regression, Decision Tree Regression, Bayesian Ridge, Random Forest Regression and Gradient Boosting Regression we predict whether the arrival of a particular flight will be delayed or not."
- **atlioglu2020supervised**: "Using a real-world airline operations dataset provided by a leading airline company, we identified optimum dataset features for optimum prediction accuracy." / "CART and KNN showed consistently good performance in almost all cases achieving 0.816 and 0.807 F-Scores respectively."
- **qu2023flight**: "we have constructed 36,287 pieces of three-level flight chain data." / "the prediction accuracy can reach 89.8%. Compared with the traditional machine learning method, the average prediction accuracy increased by 8.7 percentage points." / "the accuracy rate is 91.36%".
- **guvercin2021forecasting**: "The proposed 'Clustered Airport Modeling' (CAM) approach builds a representative time-series for each group of airports and fits a common model (e.g., REG-ARIMA) for each, using the network based features as regressors." / "The experiments on flight data over seven years using 305 US airports show that CAM provides accurate forecasts of flight delays."
- **bisandu2022social**: "We consider the most relevant instances from the training dataset, which are the delayed flights." / "The SSDCA-based DRNN provides a more accurate flight delay prediction with 0.9361 and 0.9252 accuracy rates on both dataset-1 and dataset-2, respectively."
- **cai2022deep**: "Most of the previous prediction works consider the single-airport scenario, which overlooks the time-varying spatial interactions hidden in airport networks." / "Through extensive experiments, it has been shown that the proposed approach outperforms benchmark methods with a satisfying accuracy improvement at the cost of acceptable execution time."
- **kim2024prediction**: "We collected datasets spanning over 10 years from three different airports such as ICN airport in South Korea, JFK and MDW airport in the United States, capturing flight information at six different time intervals (2, 4, 8, 16, 24, and 48 h) prior to flight departure." / "Our models achieved accuracy rates of 0.749 for ICN airport, 0.852 for JFK airport, and 0.785 for MDW airport in 2-h predictions."
- **yuan2025multi**: "The Mean Absolute Error (MAE) can reach 0.26, which is a 14.47% reduction compared with 2D CNN+GCN+LSTM." / "where the flight delay of airport outbound flights is taken as the output variable."
- **gui2020flight**: "To build a dataset for the proposed scheme, automatic dependent surveillance-broadcast (ADS-B) messages are received, pre-processed, and integrated with other information such as weather condition, flight schedule, and airport information." / "Compared with the previous schemes, the proposed random forest-based model can obtain higher prediction accuracy (90.2% for the binary classification) and can overcome the overfitting problem."
- **chen2019chained**: "Departure delay and late arriving aircraft delay are shown to be the most important features for delay prediction." / "Given the initial departure delay, the chained model is demonstrated to have the ability to predict the flight delay along the same aircraft's itinerary."
- **carvalho2021relevance**: "In this regard, this paper presents a thorough literature review of data science techniques used for investigating flight delays. This work proposes a taxonomy and compiles the initiatives used to address the flight delay studies."

## Table 2. Non-flight entries and the one sentence each would support

"Basis" says what was read: abstract (Crossref or official page) or title and venue only. Where only title and venue were read, the sentence is a standard attribution and the main writer should check the wording against the paper before relying on specifics.

| bibkey | sentence it would support | basis |
|---|---|---|
| bts2022ontime | "The flight records come from the US DOT Bureau of Transportation Statistics Reporting Carrier On-Time Performance (1987-present) table of non-stop domestic flights." | BTS Transtats page read: the table description says it holds on-time arrival and departure data for non-stop domestic flights |
| mulla2022flight | "The baseline's data are the Kaggle 'Flight Status Prediction' dataset (2018-2022), which we use to reproduce its pipeline." | Kaggle page (title, creator Rob Mulla, description "Can you predict which flights will be delayed or cancelled in 5 years of data?") |
| breiman2001random | Random forest definition. | title and venue |
| cortes1995support | Support vector classifier (RBF kernel) definition. | title and venue |
| cover1967nearest | K-nearest-neighbour rule. | title and venue |
| domingos1997optimality | Gaussian/simple Bayes classifier is competitive despite the independence assumption. | title and venue |
| breiman1984classification | Decision tree (CART) definition. Crossref lists the 2017 Routledge edition; the original 1984 date is not in the record. | Crossref record |
| chawla2002smote | SMOTE definition: over-sampling the minority class by creating synthetic minority examples. | abstract: "Our method of over-sampling the minority class involves creating synthetic minority class examples." |
| he2008adasyn | ADASYN definition: adaptive synthetic sampling for imbalanced learning. | title and venue |
| friedman2001greedy | Gradient boosting machine, the basis for histogram gradient boosting. | abstract: "A general gradient descent 'boosting' paradigm is developed for additive expansions based on any fitting criterion." |
| ke2017lightgbm | Histogram-based gradient-boosted decision trees, the design histogram gradient boosting follows. | title and venue (NeurIPS page) |
| pedregosa2011scikit | Software: scikit-learn implementations of the six classifiers, scalers and HistGradientBoosting. | title and venue (JMLR page) |
| lemaitre2017imbalanced | Software: imbalanced-learn implementations of random oversampling, SMOTE and ADASYN. | title and venue (JMLR page) |
| matthews1975comparison | Origin of the Matthews correlation coefficient. | title and venue |
| chicco2020advantages | MCC is more informative than accuracy and F1 on imbalanced data. | abstract: accuracy and F1 "can dangerously show overoptimistic inflated results, especially on imbalanced datasets"; MCC "is a more reliable statistical rate" |
| hand2001simple | Multiclass AUC extension used for the one-vs-rest ROC-AUC family of metrics. | title and venue |
| kunsch1989jackknife | Block bootstrap for dependent observations, the justification for resampling whole days. | abstract: "Bootstrap replicates are constructed by selecting blocks of length l randomly with replacement among the blocks of observations." |
| fisher2019all | Permutation-based model reliance / variable importance. | title and venue (JMLR page) |
| micci2001preprocessing | Target (historical-rate) encoding of high-cardinality categoricals with smoothing. | abstract: preprocessing scheme for high-cardinality categorical data "based on a well-established statistical method (empirical Bayes)" |
| kaufman2012leakage | Definition of leakage: "the introduction of information about the data mining target that should not be legitimately available to mine from". | abstract |
| kapoor2023leakage | Leakage causes irreproducibility in ML-based science; the baseline's evaluation design should be audited for it. | title and venue |
| bergmeir2012use | Why random k-fold cross-validation is questionable for time-dependent data and what to use instead. | title and venue |
| tashman2000out | Rolling-origin out-of-sample evaluation for forecasting. | title and venue |
| pineau2021improving | Reproducibility practices (code, data, protocol disclosure) for ML research. | title and venue (JMLR page) |

## Entries considered and not in `references.bib`

- Sternberg et al. 2017 "A review on flight delay prediction": the brief's Transport Reviews attribution is not supported. The arXiv record (1703.06118) is the preprint of Carvalho et al. 2021 and says "Please cite as: L. Carvalho, A. Sternberg, ... On the relevance of data science for flight delay research: a systematic review, Transport Reviews". It is the same work as `carvalho2021relevance`, so it was dropped as a duplicate.
- Cut only to keep the file at 36 entries (all verified): `chen2019chained`, `li2023cnn`, `rebollo2014characterization`, `efron1979bootstrap`, `cox1958regression`, `sculley2015hidden`, `merkel2014docker`. BibTeX below.
- Merkel (Linux Journal): the page confirms author, title and a posting date of May 19, 2014; issue, volume and article number could not be confirmed and are omitted.

## Reserve BibTeX (verified, not in `references.bib`)

```bibtex
% verified: crossref 2026-12-21
@inproceedings{chen2019chained,
  author = {Chen, Jun and Li, Meng},
  title = {Chained Predictions of Flight Delay Using Machine Learning},
  booktitle = {Proc. {AIAA} {SciTech} 2019 Forum},
  year = {2019},
  month = jan,
  doi = {10.2514/6.2019-1661},
  url = {https://doi.org/10.2514/6.2019-1661}
}

% verified: crossref 2026-12-21
@article{li2023cnn,
  author = {Li, Qiang and Guan, Xinjia and Liu, Jinpeng},
  title = {A {CNN-LSTM} framework for flight delay prediction},
  journal = {Expert Syst. Appl.},
  volume = {227},
  note = {{A}rt. no. 120287},
  year = {2023},
  month = oct,
  doi = {10.1016/j.eswa.2023.120287},
  url = {https://doi.org/10.1016/j.eswa.2023.120287}
}

% verified: crossref 2026-12-21
@article{rebollo2014characterization,
  author = {Rebollo, Juan Jose and Balakrishnan, Hamsa},
  title = {Characterization and prediction of air traffic delays},
  journal = {Transp. Res. Part C: Emerg. Technol.},
  volume = {44},
  pages = {231--241},
  year = {2014},
  month = jul,
  doi = {10.1016/j.trc.2014.04.007},
  url = {https://doi.org/10.1016/j.trc.2014.04.007}
}

% verified: crossref 2026-12-21
@article{efron1979bootstrap,
  author = {Efron, B.},
  title = {Bootstrap Methods: Another Look at the Jackknife},
  journal = {Ann. Statist.},
  volume = {7},
  number = {1},
  pages = {1--26},
  year = {1979},
  month = jan,
  doi = {10.1214/aos/1176344552},
  url = {https://doi.org/10.1214/aos/1176344552}
}

% verified: crossref 2026-12-21
@article{cox1958regression,
  author = {Cox, D. R.},
  title = {The Regression Analysis of Binary Sequences},
  journal = {J. R. Stat. Soc. Ser. B (Methodol.)},
  volume = {20},
  number = {2},
  pages = {215--232},
  year = {1958},
  month = jul,
  doi = {10.1111/j.2517-6161.1958.tb00292.x},
  url = {https://doi.org/10.1111/j.2517-6161.1958.tb00292.x}
}

% verified: neurips 2026-12-21
@inproceedings{sculley2015hidden,
  author = {Sculley, D. and Holt, Gary and Golovin, Daniel and Davydov, Eugene and Phillips, Todd and Ebner, Dietmar and Chaudhary, Vinay and Young, Michael and Crespo, Jean-Fran{\c{c}}ois and Dennison, Dan},
  title = {Hidden technical debt in machine learning systems},
  booktitle = {Proc. Adv. Neural Inf. Process. Syst. ({NeurIPS})},
  volume = {28},
  year = {2015},
  url = {https://papers.nips.cc/paper_files/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html}
}

% verified: web 2026-12-21
@misc{merkel2014docker,
  author = {Merkel, Dirk},
  title = {Docker: Lightweight {Linux} containers for consistent development and deployment},
  howpublished = {{Linux} J.},
  year = {2014},
  url = {https://www.linuxjournal.com/content/docker-lightweight-linux-containers-consistent-development-and-deployment}
}
```
