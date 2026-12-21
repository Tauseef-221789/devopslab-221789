# Full-text upgrade of the literature comparison table

Compiled 2026-12-22. Only what the full text states is recorded. "Not stated in full text" means absent from the text that was read. Downloaded files are under `/tmp/claude-1000/s/906726964815/scratchpad/oa/<bibkey>/` (treated as data only).

## Status summary

| bibkey | full text obtained | route / reason |
|---|---|---|
| qu2023flight | yes | MDPI HTML (`page.html`, `page.txt`) |
| yuan2025multi | yes | MDPI HTML (`page.html`, `page.txt`) |
| atlioglu2020supervised | yes | DergiPark PDF via OpenAlex `oa_url` (`a.pdf`, `raw.txt`) |
| guvercin2021forecasting | yes | Bilkent repository PDF found through OpenAlex search (`a.pdf`, `raw.txt`); this is the IEEE TITS 2021 vol. 22 no. 5 article, as shown in the PDF page header |
| kim2024prediction | NO | Springer/SpringerOpen returns a 3 KB JavaScript bot-challenge page for every URL (article page, `/counter/pdf/`, `link.springer.com/content/pdf`); Europe PMC has no record; no other OA copy listed by OpenAlex/Unpaywall/Semantic Scholar. Not bypassed. |
| bisandu2022social | NO | Same Springer challenge page; the two repository copies (Cranfield DSpace, Univ. Rome Tor Vergata handle) return HTTP 403 |
| cai2022deep | NO | Only OA copy is the HAL PDF; HAL serves an Anubis bot-protection "Access Denied" page to curl and to WebFetch |
| kalliguddi2017predictive | NO | hrpub.org returns HTTP 403 (curl) and a certificate-verification failure (WebFetch); not retried with verification disabled |
| gui2020flight | NO | Closed (OpenAlex `oa_status: closed`, no OA location) |
| meel2020predicting | NO | Closed (OpenAlex and Semantic Scholar both say closed) |

Four studies upgraded to full text: Qu 2023, Yuan 2025, Atlioglu 2020, Guvercin 2021. Six remain abstract-only (kim, bisandu, cai, kalliguddi, gui, meel); their Table I rows should not change.

Note for the main writer: the table's `guvercin2021forecasting` is the TITS paper (DOI 10.1109/tits.2020.2990960, vol. 22 no. 5, May 2021). The `cai2022deep` entry is DOI 10.1109/tits.2021.3103502 (TITS 2022), whose only OA copy is the HAL PDF.

---

## qu2023flight (Qu et al., Mathematics 11(3):494, 2023)

Source: https://www.mdpi.com/2227-7390/11/3/494/htm (full text read; saved `qu2023flight/page.txt`).

1. Dataset. Chinese flight data "from March 2018 to May 2019 provided by the Civil Aviation Administration of the China East China Regional Administration (ECRA)" (Sec. 2.1). Original data "1,048,576 items"; after cleaning and flight-chain construction, "36,287 data items" (Sec. 5.1). Five delay levels with class proportion "65:20:8:4:3" (no delay, minor, moderate, high, significant). Three consecutive flights of one aircraft within 24 h form a chain; a hub airport is class 1 and the top 20 airports by flights are class 2 (Sec. 2.2).
2. Evaluation and split. Sec. 5.1: "The training set and validation set are divided in a ratio of 5:1." Sec. 5 (results, before Table 3): "the data set needs to be divided into two categories: the training set and test set." Whether the division is random or time-ordered, and the size of any separate test set, is not stated in full text. No cross-validation is mentioned.
3. Main result. Table 3: CBAM-CondenseNet accuracy 0.898, precision 0.913, recall 0.892; SimAM-CNN-MLSTM accuracy 0.9136, precision 0.825, recall 0.874. Table 8 (accuracy, %): C4.5 decision tree 78.05, SVM 80.00, ATD Bayesian network 80.00, ANN 86.30, CBAM-CondenseNet 89.80, SimAM-CNN-MLSTM 91.36. The abstract's "8.7 percentage points above traditional ML on average" is consistent with these. Models are named "CNN-MLSTM with SimAM" in the abstract and "SimAM-CNN-MLSTM" in the body.
4. Post-departure inputs. Yes for the preceding legs. Sec. 2.1: "key sample attributes include flight number, aircraft number, actual departure/arrival airport, flight path, planned departure/arrival time, actual departure/arrival time, planned departure/arrival airport, planned aircraft type, cruise altitude, cruise speed ... a total of 38 attributes." Each chain input carries the information of three consecutive flights of the same aircraft (Sec. 2.2), so actual times of earlier legs are inputs. The exact feature subset fed to the network is not listed. The target is described inconsistently: Sec. 2.2 says labels come from "the difference value between the flight planned arrival time and the flight actual arrival time", while Sec. 5 says experiments predict "the departure flight delay levels of class 3 airports".

Proposed Table I row:

`Qu et al.\ (2023)~\cite{qu2023flight} & Delay level (5 classes) of a third flight in a three-flight aircraft chain & ECRA China, Mar 2018--May 2019; 1,048,576 flights, 36,287 chains & CBAM-CondenseNet; CNN-MLSTM with SimAM & Train:validation 5:1; test set not sized; random or time-ordered not stated & Accuracy 89.8\% and 91.36\% (C4.5 78.05\%) & Chain inputs include earlier legs' actual times; split not time-ordered as far as stated \\`

---

## yuan2025multi (Yuan et al., Aerospace 12(3):246, 2025)

Source: https://www.mdpi.com/2226-4310/12/3/246/htm (full text read; saved `yuan2025multi/page.txt`).

1. Dataset. Sec. 4.1: "the flight data were collected from Beijing Capital International Airport (PEK) during 1 December 2017 to 30 November 2018 ... These data consist of a set of 305,643 flights." Each record holds "inbound and outbound date (UTC time), flight ID, aircraft type, apron area, runway information, historical time of aircraft taxiing record point, inbound and outbound point, inbound and outbound direction, and delay time"; hourly weather for 2018 is added as dummy variables.
2. Evaluation and split. Sec. 4.3: "All benchmark methods use the same input variables for training and test to ensure the comparability of models." No train/test ratio, validation scheme, cross-validation or temporal ordering is given. Sec. 4.3 also varies dataset size ("monthly, quarterly, semi-yearly, and annual historical data") for a robustness check. Not stated in full text: the split itself.
3. Main result. Table 2 (regression, units as printed "MAE (min)"): 3DF-DSCL MAE 0.260, RMSE 0.363, MAPE 0.053; 2D CNN+GCN+LSTM MAE 0.304, RMSE 0.454, MAPE 0.163; 3D CNN+LSTM MAE 0.341; LSTM MAE 0.430; ARIMA MAE 0.681; CNN 0.581; GCN 0.584. Abstract: "MAE can reach 0.26, which is a 14.47% reduction compared with 2D CNN+GCN+LSTM" (0.260 vs 0.304 is a 14.5% reduction). An MAE of 0.26 min is as printed; the unit and the delay scale are not explained in the text, so the figure should not be compared with minute-level delay errors elsewhere.
4. Post-departure inputs. Yes, in the operational sense. Table 1 lists "Historic delay: Historic delay time of each flight (min)", scheduled flow, and "Aircraft operation status: Historic aircraft operation status of flight flow for each moving stages". Sec. 3.1.2 defines five aircraft operation stages "closing the hatch stage, removing the chocks stage, holding-point stage, exiting clearance stage and departure stage", and the abstract says the input integrates "the trajectory system of aircraft movement in the terminal area". These are ground-movement states recorded close to or after pushback, so the setting is not a pre-departure schedule-only setting.

Proposed Table I row:

`Yuan et al.\ (2025)~\cite{yuan2025multi} & Departure delay at PEK (regression) & Beijing Capital, Dec 2017--Nov 2018, 305,643 flights, plus hourly weather & 3D-CNN, GCN, LSTM hybrid (3DF-DSCL) & Split not stated; same inputs for all benchmarks & MAE 0.260 (2D CNN+GCN+LSTM 0.304; unit as printed) & Inputs include taxi-stage movement and historic delay; single airport; split not given \\`

---

## atlioglu2020supervised (Atlioglu et al., Sakarya Univ. J. Sci. 24(6):1223-1231, 2020)

Source: https://dergipark.org.tr/en/download/article-file/1024766 (PDF read; saved `atlioglu2020supervised/raw.txt`).

1. Dataset. Sec. 3.1 (p. 1225): "The dataset used in this study was provided by a leading airline company in Turkey. It contains 8,086 lines of data records that belonged to operations of the Dammam King Fahd International Airport, Saudi Arabia, during the three-year period from January 1st, 2017 to December 9th, 2019." Sec. 3.2: label is delay if etad_stad (estimated minus scheduled time, minutes) exceeds 15 min; class counts "1,174 delay and 6,912 no-delay records". Note this is the difference between estimated and scheduled times, not an actual-versus-scheduled delay.
2. Evaluation and split. Sec. 3.4 (p. 1226-1227): "we applied 10-fold cross validation to get more reliable model performance prediction since our datasets were imbalanced and number of training and testing data instances were quite small." Sec. 4: "We trained 11 machine learning models and tested them on six experiment datasets using 10-fold cross validation." Stratification, shuffling and temporal ordering are not stated in full text. Default scikit-learn parameters were used for all classifiers; precision, recall and F-score are class-weighted averages (Sec. 3.4).
3. Main result. Tables 4-9 (precision/recall/F-score/ROC area): on Experiment Datasets 1 and 3, CART 0.814/0.861/0.816/0.532 and KNN F-score 0.807; XGB and LGBM 0.801-0.809 depending on dataset; GBM about 0.798-0.810. Many models sit at F-score 0.799 with ROC area 0.500, which is what an all-no-delay predictor gives on 85% no-delay data (recall 0.863); the authors note low ROC area values explicitly. The abstract's "0.816 and 0.807 F-Scores" matches the CART and KNN rows. Accuracy is not reported.
4. Post-departure inputs. Not in the usual sense, but the inputs are not a schedule-only set either. Table 2: the experiment datasets use only one-hot categorical variables (origin, ac_subtype, gate_resource_id, stand_resource_id, flight_category) plus the year of etad, with 71, 70, 66, 52, 39 and 20 features; Sec. 3.2: "The variables other than the categorical ones are simply ignored" (so passenger count and all time columns are dropped). Sec. 4.1: gate and stand resource IDs "play highly important role", and Datasets 4-6, which lack them, score far lower. These IDs are operational assignments and may be fixed late; the text does not say when they are known.

Proposed Table I row:

`Atlioglu et al.\ (2020)~\cite{atlioglu2020supervised} & Binary: estimated minus scheduled time above 15 min & One airline, Dammam airport, Jan 2017--Dec 2019, 8,086 records (1,174 delayed) & 11 models incl.\ CART, KNN, GBM, XGB, LGBM; one-hot categoricals & 10-fold CV; stratification and order not stated & Weighted F-score: CART 0.816, KNN 0.807, boosting about 0.80--0.81; ROC area 0.50--0.53 & Small proprietary set; gate and stand IDs dominate; label is estimated-versus-scheduled time \\`

---

## guvercin2021forecasting (Guvercin, Ferhatosmanoglu and Gedik, IEEE TITS 22(5):3178-3189, 2021)

Source: https://repository.bilkent.edu.tr/bitstreams/a611f3c7-230c-4f99-900c-50b3fa7e83f8/download (author PDF with IEEE header; saved `guvercin2021forecasting/raw.txt`). Author names are from the bibliographic record, not checked in the PDF text extract.

1. Dataset. Sec. IV: "We used the data set provided by RITA ... that contains 7 years of flight records in the United States for the years 2006 to 2012." Sec. III-B: "The data sets are collected from http://www.transtats.bts.gov/"; 305 airports, 4,622 edges. Target series: "the flight arrival delay time series of each airport", with arrival delay "the difference between the scheduled arrival time and the actual arrival time"; aggregated into three-hour periods.
2. Evaluation and split. Sec. IV: "A delay timeseries of length 2920 for each year is used for each airport. We took the first 2680 time points to build the models and made the forecasts for the remaining 240 points." This is a time-ordered train/forecast split (first 2,680 points of each year versus the last 240, about 4 weeks), repeated per year and airport. Accuracy is reported "for every week (4 weeks for 240 points)" using MAPE and MAE.
3. Main result. Sec. IV-D, by MAPE relative to the individual-SARIMA baseline ISM: on maximum time series, "TSDWT-RAM shows an average of 55% improvement in terms of average MAPE of forecasts over the baseline" (range 43%-62% by year); GTC-RAM 25% and TSDFT-RAM 18% on average. On median time series TSDWT-RAM averages 18%. Conclusion: CAM "is found to be as good as LSTM". Absolute MAPE and MAE values are given in figures, not in text.
4. Post-departure inputs. Not applicable in the per-flight sense: this is an airport-level time series of arrival delays (past delays of the same series plus network regressors such as betweenness centrality, in-degree and articulation points). The forecast is made from earlier time points of the series.

Proposed Table I row:

`Guvercin et al.\ (2021)~\cite{guvercin2021forecasting} & Airport arrival-delay forecasting, 3-hour series & BTS/RITA 2006--2012, 305 US airports & Clustered airport modeling, REG-ARIMA with network regressors; SARIMA baseline & Time-ordered: first 2,680 of 2,920 points per year train, last 240 forecast & MAPE 55\% below individual SARIMA (max series, TSDWT-RAM); about as good as LSTM & Airport-level series, not per-flight classification \\`

---

## Studies where no full text could be obtained (rows unchanged)

- kim2024prediction (J Big Data 11, 2024; DOI 10.1186/s40537-023-00867-5): publisher declares OA, but the site gave only a JavaScript challenge page to curl. Table I row stays abstract-based; split "not reported" remains a statement about the abstract. A reader with a normal browser can open https://journalofbigdata.springeropen.com/articles/10.1186/s40537-023-00867-5 and check the "Data" and "Methods" sections for the split and for the feature list (which matters, because 2-48 h lead-time inputs are the paper's closest match to a pre-departure framing).
- bisandu2022social (Neural Comput. Appl. 2022; DOI 10.1007/s00521-022-06898-y): Springer challenge page; repository copies return 403.
- cai2022deep (IEEE TITS 2022; DOI 10.1109/tits.2021.3103502): HAL copy behind Anubis bot protection.
- kalliguddi2017predictive (Univers. J. Manag. 5(10), 2017; DOI 10.13189/ujm.2017.051003): hrpub.org returns 403 or fails certificate verification; OA copy exists at http://www.hrpub.org/download/20171130/UJM3-12110417.pdf.
- gui2020flight (IEEE TVT 2020; DOI 10.1109/tvt.2019.2954094) and meel2020predicting (SPIN 2020; DOI 10.1109/spin48934.2020.9071159): closed access, no OA copy.

## Suggested wording change for the main text (optional)

Table I cells that can move from "not reported" to a stated value: Qu (split 5:1 train:validation), Yuan (period and size; split still not given), Atlioglu (dataset, 10-fold CV), Guvercin (data source BTS, 2006-2012, time-ordered split). The \textsuperscript{a} footnote marker (abstract-only) should be dropped for these four rows, not for the other six. Related-work text at lines 41, 55 and 57 of `paper/sections/02_related.tex` also says "the abstract reports ..." for Meel, Atlioglu, Qu, Yuan and Guvercin; for the four upgraded studies that clause should name the full text instead.
